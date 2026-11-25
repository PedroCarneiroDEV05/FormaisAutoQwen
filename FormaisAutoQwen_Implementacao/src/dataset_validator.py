"""Validação, deduplicação, divisão sem vazamento e auditoria do dataset V3."""

from __future__ import annotations

import json
import random
import re
from collections import Counter, defaultdict
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

from .afd_engine import validar_especificacao_afd
from .afd_models import EspecificacaoAFD, Transicao
from .dataset_generator import ExemploGerado

_RE_ESPACOS = re.compile(r"\s+")

# Famílias que coincidem tematicamente com as questões dos benchmarks fixos legados
# (avaliacao_afd_v3.jsonl e avaliacao_independente_base_vs_v2_20261030.json).
# São direcionadas obrigatoriamente para o conjunto 'test' para evitar vazamento em 'train'.
GRUPOS_RESERVADOS_PARA_TESTE = {
    "fam_termina_1simb_01_1",     # palavras binárias terminadas em 1 (avaliacao_afd_v3 ID 1, 2)
    "fam_termina_par_01",         # palavras terminadas em 01 (avaliacao_indep ID 2)
    "fam_exat_1_01_1",            # exatamente um símbolo 1 (avaliacao_indep ID 4)
    "fam_comeca_min2_01_1",       # começa com 1 e comprimento >= 2 (avaliacao_indep ID 8)
    "fam_mult_2_01_0",            # paridade de zeros sobre {0,1} (próximo a avaliacao_indep ID 3)
}


@dataclass
class ResultadoAuditoriaDataset:
    """Estatísticas consolidadas e eventuais erros encontrados na validação do dataset."""

    total_bruto: int
    total_valido_unico: int
    duplicatas_removidas: int
    erros_validacao: list[str] = field(default_factory=list)
    vazamentos_entre_splits: list[str] = field(default_factory=list)
    sobreposicoes_com_legado: list[str] = field(default_factory=list)
    distribuicao_splits: dict[str, int] = field(default_factory=dict)
    distribuicao_categorias: dict[str, int] = field(default_factory=dict)
    distribuicao_categorias_por_split: dict[str, dict[str, int]] = field(default_factory=dict)
    distribuicao_estados: dict[str, int] = field(default_factory=dict)
    distribuicao_alfabetos: dict[str, int] = field(default_factory=dict)
    auditoria_legado_v3: dict[str, Any] = field(default_factory=dict)


def _normalizar_texto(texto: str) -> str:
    return _RE_ESPACOS.sub(" ", texto.strip().lower())


def validar_schema_jsonl_dict(registro: dict[str, Any]) -> tuple[bool, str | None]:
    """Verifica se o registro segue o padrão conversacional compatível com SFTTrainer."""
    if not isinstance(registro, dict) or "messages" not in registro:
        return False, "Campo obrigatório 'messages' ausente."
    msgs = registro["messages"]
    if not isinstance(msgs, list) or len(msgs) != 2:
        return False, "'messages' deve conter exatamente 2 turnos (user e assistant)."
    if msgs[0].get("role") != "user" or msgs[1].get("role") != "assistant":
        return False, "Papéis inválidos em 'messages'; esperado ['user', 'assistant']."
    u_txt = msgs[0].get("content", "")
    a_txt = msgs[1].get("content", "")
    if not isinstance(u_txt, str) or not u_txt.strip():
        return False, "Conteúdo da pergunta ('user') está vazio."
    if not isinstance(a_txt, str) or not a_txt.strip():
        return False, "Conteúdo da resposta ('assistant') está vazio."
    return True, None


def deduplicar_exemplos(exemplos: list[ExemploGerado]) -> tuple[list[ExemploGerado], int]:
    """Remove exemplos duplicados por pergunta normalizada e por par completo."""
    vistos_pergunta: set[str] = set()
    vistos_par: set[tuple[str, str]] = set()
    unicos: list[ExemploGerado] = []
    removidos = 0

    for ex in exemplos:
        chave_p = _normalizar_texto(ex.pergunta)
        chave_par = (chave_p, _normalizar_texto(ex.resposta))
        if chave_p in vistos_pergunta or chave_par in vistos_par:
            removidos += 1
            continue
        vistos_pergunta.add(chave_p)
        vistos_par.add(chave_par)
        unicos.append(ex)

    return unicos, removidos


def validar_exemplos_gerados(exemplos: list[ExemploGerado]) -> list[str]:
    """Valida metadados simbólicos e schema JSONL de todos os exemplos gerados."""
    erros: list[str] = []
    for ex in exemplos:
        if not ex.validado_simbolicamente:
            erros.append(f"[{ex.exemplo_id}] Exemplo marcado como não validado simbolicamente.")
        ok_schema, msg_schema = validar_schema_jsonl_dict(ex.para_jsonl_dict())
        if not ok_schema:
            erros.append(f"[{ex.exemplo_id}] Falha de schema JSONL: {msg_schema}")
        if len(ex.resposta) < 40:
            erros.append(f"[{ex.exemplo_id}] Resposta excessivamente curta ({len(ex.resposta)} chars).")
    return erros


def dividir_sem_vazamento(
    exemplos: list[ExemploGerado],
    proporcao_train: float = 0.75,
    proporcao_val: float = 0.125,
    seed: int = 42,
) -> dict[str, list[ExemploGerado]]:
    """Divide exemplos em train/val/test agrupando estritamente por grupo_split.

    Garante que todas as variações derivadas de uma mesma família/autômato fiquem no
    mesmo conjunto, impedindo vazamento semântico entre treino, validação e teste.
    """
    por_grupo: dict[str, list[ExemploGerado]] = defaultdict(list)
    for ex in exemplos:
        por_grupo[ex.grupo_split].append(ex)

    grupos_fund = sorted(g for g in por_grupo if g.startswith("fund_"))
    grupos_reservados = sorted(g for g in por_grupo if g in GRUPOS_RESERVADOS_PARA_TESTE)
    grupos_familias = sorted(
        g for g in por_grupo if not g.startswith("fund_") and g not in GRUPOS_RESERVADOS_PARA_TESTE
    )

    rng = random.Random(seed)
    rng.shuffle(grupos_fund)
    rng.shuffle(grupos_familias)

    splits: dict[str, list[ExemploGerado]] = {"train": [], "val": [], "test": []}

    # 1. Famílias reservadas (próximas ao benchmark legado) vão exclusivamente para test
    for g in grupos_reservados:
        splits["test"].extend(por_grupo[g])

    # 2. Distribui grupos de fundamentos para garantir presença em todos os splits
    n_fund = len(grupos_fund)
    if n_fund >= 3:
        n_val_f = max(1, round(n_fund * proporcao_val))
        n_test_f = max(1, round(n_fund * (1.0 - proporcao_train - proporcao_val)))
        for g in grupos_fund[:n_val_f]:
            splits["val"].extend(por_grupo[g])
        for g in grupos_fund[n_val_f : n_val_f + n_test_f]:
            splits["test"].extend(por_grupo[g])
        for g in grupos_fund[n_val_f + n_test_f :]:
            splits["train"].extend(por_grupo[g])
    else:
        for g in grupos_fund:
            splits["train"].extend(por_grupo[g])

    # 3. Distribui os demais grupos de famílias entre train, val e test
    total_grupos_fam = len(grupos_familias) + len(grupos_reservados)
    alvo_test_fam = max(len(grupos_reservados) + 2, round(total_grupos_fam * (1.0 - proporcao_train - proporcao_val)))
    faltam_test = max(0, alvo_test_fam - len(grupos_reservados))
    alvo_val_fam = max(3, round(total_grupos_fam * proporcao_val))

    for g in grupos_familias[:alvo_val_fam]:
        splits["val"].extend(por_grupo[g])
    for g in grupos_familias[alvo_val_fam : alvo_val_fam + faltam_test]:
        splits["test"].extend(por_grupo[g])
    for g in grupos_familias[alvo_val_fam + faltam_test :]:
        splits["train"].extend(por_grupo[g])

    for nome in splits:
        rng.shuffle(splits[nome])

    return splits


def verificar_vazamento_splits(splits: dict[str, list[ExemploGerado]]) -> list[str]:
    """Verifica ausência de sobreposição de grupo_split, pergunta ou assinatura entre splits."""
    vazamentos: list[str] = []
    nomes = ("train", "val", "test")

    grupos_por_split = {n: {e.grupo_split for e in splits[n]} for n in nomes}
    perguntas_por_split = {n: {_normalizar_texto(e.pergunta) for e in splits[n]} for n in nomes}
    assinaturas_por_split = {n: {e.assinatura_automato for e in splits[n]} for n in nomes}

    for i in range(len(nomes)):
        for j in range(i + 1, len(nomes)):
            a, b = nomes[i], nomes[j]
            inter_g = grupos_por_split[a] & grupos_por_split[b]
            if inter_g:
                vazamentos.append(f"Vazamento de grupo_split entre {a} e {b}: {sorted(inter_g)}")
            inter_p = perguntas_por_split[a] & perguntas_por_split[b]
            if inter_p:
                vazamentos.append(f"Vazamento de pergunta idêntica entre {a} e {b}: {len(inter_p)} ocorrência(s)")
            inter_s = assinaturas_por_split[a] & assinaturas_por_split[b]
            if inter_s:
                vazamentos.append(f"Vazamento de assinatura entre {a} e {b}: {sorted(inter_s)}")

    return vazamentos


def auditar_dataset_legado_v3(
    caminho_afd_v3: Path | None,
    caminhos_eval_legado: list[Path] | None = None,
) -> dict[str, Any]:
    """Audita (somente leitura) o afd_v3.jsonl legado e checa duplicatas/vazamentos."""
    if caminho_afd_v3 is None or not caminho_afd_v3.is_file():
        return {"disponivel": False}

    linhas = [json.loads(l) for l in caminho_afd_v3.read_text(encoding="utf-8").splitlines() if l.strip()]
    perguntas_legado = []
    erros_schema = []
    for idx, row in enumerate(linhas, start=1):
        if "mensagens" not in row:
            erros_schema.append(f"Linha {idx}: chave 'mensagens' ausente.")
            continue
        msgs = row["mensagens"]
        if len(msgs) != 2 or msgs[0].get("role") != "user" or msgs[1].get("role") != "assistant":
            erros_schema.append(f"Linha {idx}: estrutura de papéis inválida.")
        else:
            perguntas_legado.append((idx, msgs[0]["content"]))

    eval_perguntas: list[tuple[str, str]] = []
    for p_eval in caminhos_eval_legado or []:
        if not p_eval.is_file():
            continue
        if p_eval.suffix == ".jsonl":
            for row in [json.loads(l) for l in p_eval.read_text(encoding="utf-8").splitlines() if l.strip()]:
                if "pergunta" in row:
                    eval_perguntas.append((p_eval.name, row["pergunta"]))
        elif p_eval.suffix == ".json":
            dados = json.loads(p_eval.read_text(encoding="utf-8"))
            if isinstance(dados, list):
                for row in dados:
                    if isinstance(row, dict) and "pergunta" in row:
                        eval_perguntas.append((p_eval.name, row["pergunta"]))

    colisoes = []
    for idx, q_treino in perguntas_legado:
        q_norm = _normalizar_texto(q_treino)
        for nome_eval, q_eval in eval_perguntas:
            e_norm = _normalizar_texto(q_eval)
            # Checagem por substring significativa ou alta sobreposição de palavras-chave
            palavras_t = set(re.findall(r"\w+", q_norm))
            palavras_e = set(re.findall(r"\w+", e_norm))
            if not palavras_t or not palavras_e:
                continue
            jaccard = len(palavras_t & palavras_e) / len(palavras_t | palavras_e)
            if jaccard >= 0.45 or ("q0,a)=q1" in q_norm and "q0,a)=q1" in e_norm):
                colisoes.append(
                    {
                        "linha_afd_v3": idx,
                        "arquivo_eval": nome_eval,
                        "similaridade_jaccard": round(jaccard, 3),
                        "pergunta_treino": q_treino,
                    }
                )

    return {
        "disponivel": True,
        "arquivo": str(caminho_afd_v3),
        "total_exemplos": len(linhas),
        "erros_schema_ou_chave": [
            "Usa chave 'mensagens' (português) em vez de 'messages' (padrão SFTTrainer)."
        ]
        + erros_schema,
        "colisoes_detectadas_com_eval": colisoes,
    }


def verificar_sobreposicao_treino_com_legado(
    exemplos_train: list[ExemploGerado],
    caminhos_eval_legado: list[Path] | None = None,
) -> list[str]:
    """Verifica se alguma pergunta do novo treino coincide exatamente com avaliações legadas."""
    perguntas_eval: set[str] = set()
    for p_eval in caminhos_eval_legado or []:
        if not p_eval.is_file():
            continue
        if p_eval.suffix == ".jsonl":
            for row in [json.loads(l) for l in p_eval.read_text(encoding="utf-8").splitlines() if l.strip()]:
                if "pergunta" in row:
                    perguntas_eval.add(_normalizar_texto(row["pergunta"]))
        elif p_eval.suffix == ".json":
            dados = json.loads(p_eval.read_text(encoding="utf-8"))
            if isinstance(dados, list):
                for row in dados:
                    if isinstance(row, dict) and "pergunta" in row:
                        perguntas_eval.add(_normalizar_texto(row["pergunta"]))

    sobreposicoes: list[str] = []
    for ex in exemplos_train:
        if _normalizar_texto(ex.pergunta) in perguntas_eval:
            sobreposicoes.append(f"[{ex.exemplo_id}] Coincide exatamente com pergunta de avaliação legada.")
    return sobreposicoes


def construir_auditoria(
    total_bruto: int,
    exemplos_unicos: list[ExemploGerado],
    duplicatas_removidas: int,
    splits: dict[str, list[ExemploGerado]],
    erros_validacao: list[str],
    vazamentos: list[str],
    sobreposicoes_legado: list[str],
    auditoria_legado: dict[str, Any],
) -> ResultadoAuditoriaDataset:
    """Agrega estatísticas finais e validações do dataset V3."""
    cat_counter = Counter(e.categoria for e in exemplos_unicos)
    est_counter = Counter(str(e.num_estados) for e in exemplos_unicos)
    alf_counter = Counter("{" + ",".join(e.alfabeto) + "}" if e.alfabeto else "(conceitual)" for e in exemplos_unicos)

    cat_por_split: dict[str, dict[str, int]] = {}
    for nome, lista in splits.items():
        cat_por_split[nome] = dict(sorted(Counter(e.categoria for e in lista).items()))

    return ResultadoAuditoriaDataset(
        total_bruto=total_bruto,
        total_valido_unico=len(exemplos_unicos),
        duplicatas_removidas=duplicatas_removidas,
        erros_validacao=erros_validacao,
        vazamentos_entre_splits=vazamentos,
        sobreposicoes_com_legado=sobreposicoes_legado,
        distribuicao_splits={k: len(v) for k, v in splits.items()},
        distribuicao_categorias=dict(sorted(cat_counter.items())),
        distribuicao_categorias_por_split=cat_por_split,
        distribuicao_estados=dict(sorted(est_counter.items(), key=lambda kv: int(kv[0]))),
        distribuicao_alfabetos=dict(sorted(alf_counter.items())),
        auditoria_legado_v3=auditoria_legado,
    )


def exportar_splits_jsonl(splits: dict[str, list[ExemploGerado]], pasta_saida: Path) -> dict[str, Path]:
    """Salva train.jsonl, val.jsonl e test.jsonl no formato compatível com TRL."""
    pasta_saida.mkdir(parents=True, exist_ok=True)
    arquivos: dict[str, Path] = {}
    for nome, lista in splits.items():
        destino = pasta_saida / f"{nome}.jsonl"
        with destino.open("w", encoding="utf-8") as f:
            for ex in lista:
                f.write(json.dumps(ex.para_jsonl_dict(), ensure_ascii=False) + "\n")
        arquivos[nome] = destino
    return arquivos


def gerar_relatorio_markdown(auditoria: ResultadoAuditoriaDataset) -> str:
    """Formata relatório técnico completo em Markdown sobre o dataset V3 gerado."""
    linhas = [
        "# Relatório de Geração e Validação do Dataset — FormaisAutoQwen V3",
        "",
        "## 1. Resumo Quantitativo",
        f"- **Total bruto gerado:** {auditoria.total_bruto}",
        f"- **Duplicatas removidas:** {auditoria.duplicatas_removidas}",
        f"- **Total válido e único:** {auditoria.total_valido_unico}",
        f"- **Erros de validação simbólica/schema:** {len(auditoria.erros_validacao)}",
        f"- **Vazamentos detectados entre train/val/test:** {len(auditoria.vazamentos_entre_splits)}",
        f"- **Sobreposições exatas do treino com benchmarks legados:** {len(auditoria.sobreposicoes_com_legado)}",
        "",
        "## 2. Distribuição por Conjunto (Splits sem Vazamento)",
        "| Conjunto | Quantidade | Percentual |",
        "|---|---:|---:|",
    ]

    total = max(1, auditoria.total_valido_unico)
    for nome in ("train", "val", "test"):
        qtd = auditoria.distribuicao_splits.get(nome, 0)
        pct = 100.0 * qtd / total
        linhas.append(f"| `{nome}` | {qtd} | {pct:.1f}% |")

    linhas.extend([
        "",
        "## 3. Distribuição por Categoria",
        "| Categoria | Total | `train` | `val` | `test` |",
        "|---|---:|---:|---:|---:|",
    ])
    for cat, qtd in auditoria.distribuicao_categorias.items():
        tr = auditoria.distribuicao_categorias_por_split.get("train", {}).get(cat, 0)
        va = auditoria.distribuicao_categorias_por_split.get("val", {}).get(cat, 0)
        te = auditoria.distribuicao_categorias_por_split.get("test", {}).get(cat, 0)
        linhas.append(f"| `{cat}` | {qtd} | {tr} | {va} | {te} |")

    linhas.extend([
        "",
        "## 4. Diversidade Estrutural (Estados e Alfabetos)",
        "### Quantidade de Estados",
        "| Estados | Exemplos |",
        "|---|---:|",
    ])
    for est, qtd in auditoria.distribuicao_estados.items():
        rotulo = "Conceitual (sem autômato fixo)" if est == "0" else f"{est} estados"
        linhas.append(f"| {rotulo} | {qtd} |")

    linhas.extend([
        "",
        "### Alfabetos Utilizados",
        "| Alfabeto Σ | Exemplos |",
        "|---|---:|",
    ])
    for alf, qtd in auditoria.distribuicao_alfabetos.items():
        linhas.append(f"| `{alf}` | {qtd} |")

    linhas.extend(["", "## 5. Erros e Inconsistências Encontrados"])
    if auditoria.erros_validacao:
        linhas.append("### Erros no novo dataset gerado")
        linhas.extend(f"- {e}" for e in auditoria.erros_validacao)
    else:
        linhas.append("- **Novo dataset V3:** 0 erros de schema ou validação simbólica encontrados.")

    if auditoria.vazamentos_entre_splits:
        linhas.append("### Vazamentos entre splits")
        linhas.extend(f"- {v}" for v in auditoria.vazamentos_entre_splits)
    else:
        linhas.append("- **Isolamento de splits:** 0 vazamentos entre `train`, `val` e `test`.")

    leg = auditoria.auditoria_legado_v3
    if leg.get("disponivel"):
        linhas.extend([
            "",
            "### Auditoria do rascunho legado (`afd_v3.jsonl`, não incluído sem saneamento)",
            f"- Total de registros no arquivo legado: {leg.get('total_exemplos')}",
            "- Problemas de schema identificados:",
        ])
        for err in leg.get("erros_schema_ou_chave", []):
            linhas.append(f"  - {err}")
        colisoes = leg.get("colisoes_detectadas_com_eval", [])
        linhas.append(f"- Colisões de conteúdo detectadas com arquivos de avaliação legados: **{len(colisoes)}**")
        for col in colisoes[:10]:
            linhas.append(
                f"  - Linha {col['linha_afd_v3']} (`{col['arquivo_eval']}`, Jaccard={col['similaridade_jaccard']}): "
                f"\"{col['pergunta_treino']}\""
            )

    return "\n".join(linhas) + "\n"
