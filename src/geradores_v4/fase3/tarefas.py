"""Geracao das seis categorias de tarefas da Fase 3.

Todas as respostas de referencia sao derivadas de verificadores, simuladores,
catalogos aprovados ou parametros semanticos. Nenhuma resposta e inventada.
"""

from __future__ import annotations

import hashlib
import json
import re
from pathlib import Path
from typing import Any, Callable

from src.verificadores_v4 import validar_estrutura
from src.verificadores_v4.simulator import planejar_simulacoes

from ..families import obter_familia
from .catalogos import (
    FAMILIAS_LIBERADAS,
    InstanciaCatalogo,
    Realizacao,
    mapa_splits_fundamentos,
)

RAIZ = Path(__file__).resolve().parents[3]
CAMINHO_CATALOGO = RAIZ / "docs" / "proposta_catalogo_fundamentos_v4.md"

CC_RUBRICAS: dict[str, str] = {
    "CC1": "Definir os componentes e restricoes da familia sem exemplos concretos e sem AFD.",
    "CC2": "Identificar o mecanismo e justificar por que difere dos demais, sem estados ou transicoes.",
    "CC3": "Classificar corretamente a propriedade abstrata e justificar pela definicao dos parametros.",
    "CC4": "Deduzir consequencia coerente da definicao, sem simular palavras em AFD.",
    "CC5": "Comparar definicoes de duas familias sem usar AFDs ou tabelas.",
    "CC6": "Resolver a questao teorica com justificativa conceitual e sem artefato concreto.",
}

TIPOS_ERRO: tuple[dict[str, str], ...] = (
    {"codigo": "ESTADOS_VAZIO", "conceito": "Q nao pode ser vazio", "correcao": "Restaurar o conjunto Q original."},
    {"codigo": "ALFABETO_VAZIO", "conceito": "Sigma nao pode ser vazio", "correcao": "Restaurar o alfabeto original."},
    {"codigo": "ESTADO_INICIAL_AUSENTE", "conceito": "Q0 exige exatamente um estado", "correcao": "Restaurar o estado inicial original."},
    {"codigo": "MULTIPLOS_ESTADOS_INICIAIS", "conceito": "AFD exige estado inicial unico", "correcao": "Manter apenas o estado inicial original."},
    {"codigo": "ESTADO_INICIAL_FORA_DE_Q", "conceito": "q0 deve pertencer a Q", "correcao": "Substituir o estado inicial por um estado pertencente a Q."},
    {"codigo": "ESTADO_FINAL_FORA_DE_Q", "conceito": "F deve ser subconjunto de Q", "correcao": "Substituir o estado final invalido por um estado de F original."},
    {"codigo": "TRANSICAO_EPSILON", "conceito": "AFD nao admite transicao epsilon", "correcao": "Remover a transicao epsilon."},
    {"codigo": "TRANSICAO_ORIGEM_INVALIDA", "conceito": "A origem da transicao deve pertencer a Q", "correcao": "Restaurar a origem original da transicao."},
    {"codigo": "TRANSICAO_DESTINO_INVALIDO", "conceito": "O destino da transicao deve pertencer a Q", "correcao": "Restaurar o destino original da transicao."},
    {"codigo": "SIMBOLO_FORA_DO_ALFABETO", "conceito": "O simbolo da transicao deve pertencer a Sigma", "correcao": "Restaurar o simbolo original da transicao."},
    {"codigo": "NAO_DETERMINISMO", "conceito": "Um par (q, a) nao pode ter dois destinos", "correcao": "Remover a transicao duplicada com destino diverso."},
    {"codigo": "TRANSICAO_AUSENTE", "conceito": "Sob convencao total, todo par de Q x Sigma exige destino", "correcao": "Restaurar a transicao ausente."},
)


def _copia(value: Any) -> Any:
    return json.loads(json.dumps(value, ensure_ascii=False))


def _documento_completo(afd: Any) -> str:
    """Serializa o AFD para dentro do prompt; a resposta nao e revelada."""
    return json.dumps(_copia(afd.documento_original), ensure_ascii=False, sort_keys=True, separators=(",", ":"))


def _definicao_instancia(family_id: str, afd: Any) -> str:
    familia = obter_familia(family_id)
    parametros = (afd.documento_original.get("claimed_language") or {}).get("params", {})
    return (
        f"{familia.nome}. {familia.justificativa} Restricoes: {familia.restricoes}. "
        f"Sigma={{{','.join(sorted(afd.Sigma))}}}. Parametros={json.dumps(parametros, ensure_ascii=False, sort_keys=True)}."
    )


def _variante(task_id: str, quantidade: int) -> int:
    """Variacao deterministica de template, sem aleatoriedade."""
    return int(hashlib.sha256(task_id.encode("utf-8")).hexdigest()[:8], 16) % quantidade


def _registro(
    *,
    task_id: str,
    task_category: str,
    split: str,
    family_id: str,
    instance_id: str | None,
    parent_instance_id: str | None,
    realization_id: str | None,
    variant_id: str | None,
    transformation_id: str | None,
    task_code: str,
    source_ids: list[str],
    prompt: str,
    reference_answer: str,
    rubric: str,
    metadata: dict[str, Any],
    provenance: dict[str, Any],
) -> dict[str, Any]:
    return {
        "task_id": task_id,
        "task_category": task_category,
        "split": split,
        "family_id": family_id,
        "instance_id": instance_id,
        "parent_instance_id": parent_instance_id,
        "realization_id": realization_id,
        "variant_id": variant_id,
        "transformation_id": transformation_id,
        "task_code": task_code,
        "source_ids": source_ids,
        "prompt": prompt,
        "reference_answer": reference_answer,
        "rubric": rubric,
        "metadata": metadata,
        "provenance": provenance,
    }


def _proveniencia(realizacao: Realizacao, papel: str) -> dict[str, Any]:
    dados = _copia(realizacao.proveniencia.como_documento())
    dados["papel"] = papel
    dados["split"] = realizacao.split
    dados["source_ids"] = list(realizacao.source_ids)
    return dados


def tarefas_regulares(realizacoes: list[Realizacao]) -> list[dict[str, Any]]:
    registros: list[dict[str, Any]] = []
    for realizacao in sorted(realizacoes, key=lambda item: item.realization_id):
        afd = realizacao.afd
        parametros = afd.documento_original.get("claimed_language") or {}
        definicao = (
            obter_familia(realizacao.family_id).nome
            + " | "
            + _copia(parametros.get("params", {})).__str__()
        )
        simulacoes = planejar_simulacoes(afd)
        componentes = {
            "Q": list(afd.Q),
            "Sigma": list(afd.Sigma),
            "Q0": [afd.q0],
            "F": sorted(afd.F),
            "delta": len(afd.delta),
        }
        base = dict(
            task_category="regular_com_afd",
            split=realizacao.split,
            family_id=realizacao.family_id,
            instance_id=realizacao.instance_id,
            parent_instance_id=None,
            realization_id=realizacao.realization_id,
            variant_id=realizacao.variant_id,
            transformation_id=realizacao.transformation_id,
            source_ids=[realizacao.instance_id],
            metadata={
                "afd": _copia(afd.documento_original),
                "componentes": componentes,
                "definicao_semantica": definicao,
                "convention": afd.convention,
            },
            provenance=_proveniencia(realizacao, "realizacao_regular"),
        )
        contexto = _documento_completo(afd)
        definicao_completa = _definicao_instancia(realizacao.family_id, afd)
        aceitacao = (
            "Regra de aceitacao: uma palavra e aceita se, e somente se, o processamento termina "
            "em um estado final; sob a convencao partial_implicit_sink, transicao ausente implica rejeicao."
        )
        variantes_interp = (
            "Leia a definicao e o AFD. Identifique familia, parametros, alfabeto, Q, q0, F e a regra de aceitacao; explique o reconhecimento.",
            "A partir da definicao e do documento AFD, descreva a linguagem reconhecida e relacione cada parametro aos componentes do automato.",
            "Examine a definicao e o AFD apresentados. Qual e o criterio de aceitacao e como os parametros determinam os estados finais?",
            "Interprete a definicao e o AFD: indique alfabeto, estados, origem, estados de aceitacao e o comportamento geral do automato.",
            "Descreva a semantica da realizacao usando apenas a definicao e o AFD fornecidos; cite os parametros relevantes.",
            "Qual linguagem esse AFD reconhece? Justifique pela definicao, pelos estados finais e pela regra de transicao.",
            "Relacione a descricao formal ao comportamento do automato, indicando alfabeto, origem e aceitacao.",
            "Analise o documento AFD e a definicao: o que muda na linguagem quando os parametros variam nesta instancia?",
        )
        variantes_const = (
            "Construa um AFD para a linguagem descrita. Apresente Q, Sigma, Q0, F e a quantidade de transicoes.",
            "Projete um AFD que reconheca exatamente a linguagem descrita. Informe os componentes estruturais e o numero de transicoes.",
            "Dada a especificacao semantica, construa o AFD correspondente e liste Q, Sigma, q0, F e |delta|.",
            "Elabore o AFD da linguagem descrita e apresente seus componentes no formato solicitado.",
            "A partir da restricao fornecida, projete o automato minimo necessario e descreva seus componentes.",
            "Construa o AFD que implementa a condicao descrita; indique os estados, o alfabeto e os estados de aceitacao.",
            "Traduza a definicao da linguagem em um AFD determinístico e informe Q, Σ, q0, F e o total de transicoes.",
            "Implemente a especificacao semantica como AFD, listando seus componentes e justificando cada escolha.",
        )
        variantes_sim = (
            "Processe a palavra informada e informe o veredito final.",
            "Simule o consumo da palavra e diga se o AFD a aceita ou rejeita.",
            "Acompanhe a computacao da palavra sob a regra de aceitacao e informe o resultado.",
            "Aplique o AFD a essa entrada e apresente ACEITA ou REJEITADA.",
            "Percorra o AFD com a entrada dada e declare o estado final alcancado e o veredito.",
            "Consuma a palavra simbolo a simbolo e informe se a aceitacao ocorre.",
            "Verifique, pela simulacao formal, se essa palavra pertence a linguagem do AFD.",
            "Execute a computacao da entrada e apresente ACEITA ou REJEITADA com base no estado final.",
        )
        variantes_val = (
            "Verifique se o documento e estruturalmente valido e justifique o diagnostico.",
            "Audite o documento AFD quanto a Q, Sigma, Q0, F, determinismo, completude e epsilon; apresente o diagnostico.",
            "Aplique as regras formais da Fase 1 ao documento e diga se ele e valido, com justificativa.",
            "Examine o documento e relate se ha erros estruturais, explicando cada verificacao.",
            "Confira o envelope afd-v4-1 e as propriedades formais do AFD; emita o diagnostico.",
            "Realize a validacao estrutural completa e informe quais verificacoes passam ou falham.",
            "Avalie o documento quanto a schema, convencao, estados, transicoes e contagem declarada.",
            "Determine se o AFD e valido sob os verificadores da Fase 1 e explique cada criterio avaliado.",
        )
        items: list[tuple[str, str, str, str]] = []
        for indice, (codigo, pergunta) in enumerate(zip(("INTERPRETACAO",) * 4, variantes_interp)):
            if indice: break
            items.append((
                codigo,
                f"Definicao: {definicao_completa}\nAFD: {contexto}\n{aceitacao}\nPergunta: {pergunta}",
                f"Familia {realizacao.family_id}: {definicao}. Componentes: {json.dumps(componentes, ensure_ascii=False, sort_keys=True)}.",
                "Identificar familia, parametros, alfabeto, estados e regra de aceitacao sem inventar comportamento.",
            ))
        task_id_interp = f"F3-REG-{realizacao.realization_id}-INTERPRETACAO"
        items[-1] = (
            "INTERPRETACAO",
            f"Definicao: {definicao_completa}\nAFD: {contexto}\n{aceitacao}\nPergunta: {variantes_interp[_variante(task_id_interp, 8)]}",
            items[-1][2],
            items[-1][3],
        )
        task_id_const = f"F3-REG-{realizacao.realization_id}-CONSTRUCAO"
        items.append((
            "CONSTRUCAO",
            f"Definicao da linguagem: {definicao_completa}\nAlfabeto: {{{','.join(sorted(afd.Sigma))}}}.\n"
            f"Objetivo: construir um AFD que reconheca exatamente essa linguagem.\n"
            f"Formato esperado da resposta: Q, Sigma, Q0, F e quantidade de transicoes.\n"
            f"Pergunta: {variantes_const[_variante(task_id_const, 8)]}",
            json.dumps(componentes, ensure_ascii=False, sort_keys=True),
            "Componentes coerentes com a definicao semantica e verificaveis pelo construtor da familia.",
        ))
        for codigo, simulacao in zip(("S1", "S2", "S3"), simulacoes):
            task_id_sim = f"F3-REG-{realizacao.realization_id}-{codigo}"
            observacao = (
                f" Limitacao: {simulacao.coverage_limitation}."
                if simulacao.coverage_limitation
                else ""
            )
            objetivo = (
                "Objetivo: verificar o comportamento na palavra vazia."
                if codigo == "S1"
                else ("Objetivo: encontrar uma palavra nao vazia aceita." if codigo == "S2"
                      else "Objetivo: encontrar uma palavra nao vazia rejeitada.")
            )
            items.append((
                codigo,
                f"AFD: {contexto}\n{aceitacao}\nPalavra: {simulacao.palavra!r}.\n{objetivo}\n"
                f"Pergunta: {variantes_sim[_variante(task_id_sim, 8)]}",
                f"{simulacao.expected_result}. Palavra {simulacao.palavra!r}, classe {simulacao.coverage_class}.{observacao}",
                "Resultado obtido do simulador formal da Fase 1.",
            ))
        from src.geradores_v4.integration import diagnosticar_afd_gerado
        check = diagnosticar_afd_gerado(afd)
        task_id_val = f"F3-REG-{realizacao.realization_id}-VALIDACAO"
        items.append((
            "VALIDACAO",
            f"Documento AFD: {contexto}\nRequisitos: Q nao vazio; Sigma nao vazio; Q0 unico em Q; F subconjunto de Q; "
            f"determinismo; completude sob convencao total; nenhuma transicao epsilon; contagem declarada correta.\n"
            f"Formato esperado: VIDA ou INVALIDA com os codigos de erro.\n"
            f"Pergunta: {variantes_val[_variante(task_id_val, 8)]}",
            "VALIDA. " + "; ".join(f"{chave}={valor}" for chave, valor in sorted(check.items())),
            "Todas as verificacoes da Fase 1 retornaram verdadeiro; nenhum erro estrutural.",
        ))

        for task_code, prompt, answer, rubric in items:
            registros.append(
                _registro(
                    task_id=f"F3-REG-{realizacao.realization_id}-{task_code}",
                    task_code=task_code,
                    prompt=f"Instancia {realizacao.instance_id}. {prompt}",
                    reference_answer=answer,
                    rubric=rubric,
                    **base,
                )
            )
    return registros


def tarefas_eq(realizacoes: list[Realizacao]) -> list[dict[str, Any]]:
    registros: list[dict[str, Any]] = []
    pares: dict[str, list[Realizacao]] = {}
    for realizacao in realizacoes:
        pares.setdefault(realizacao.instance_id, []).append(realizacao)
    for instance_id, membros in sorted(pares.items()):
        if len(membros) != 2:
            raise RuntimeError(f"Par EQ incompleto: {instance_id}")
        primeiro, segundo = sorted(membros, key=lambda item: item.realization_id)
        equivalente, contraexemplo = primeiro.afd.equivale_a(segundo.afd)
        if not equivalente:
            raise RuntimeError(f"Par nao equivalente: {instance_id}: {contraexemplo!r}")
        registros.append(
            _registro(
                task_id=f"F3-EQ-{instance_id}",
                task_category="EQ",
                split=primeiro.split,
                family_id=primeiro.family_id,
                instance_id=instance_id,
                parent_instance_id=instance_id,
                realization_id=primeiro.realization_id,
                variant_id="PAR",
                transformation_id=segundo.transformation_id,
                task_code="EQUIVALENCIA",
                source_ids=[primeiro.realization_id, segundo.realization_id],
                prompt=(
                    f"Instancia-pai {instance_id}.\n"
                    f"AFD 1 ({primeiro.realization_id}): {_documento_completo(primeiro.afd)}\n"
                    f"AFD 2 ({segundo.realization_id}): {_documento_completo(segundo.afd)}\n"
                    "Definicao de equivalencia: dois AFDs sao equivalentes se reconhecem exatamente a mesma linguagem, "
                    "ou seja, se toda palavra e aceita por ambos ou rejeitada por ambos.\n"
                    "Pergunta: determine o veredito de equivalencia, justifique e, se nao forem equivalentes, "
                    "apresente um contraexemplo. Nao presuma equivalencia apenas pela semelhanca estrutural."
                ),
                reference_answer=(
                    "EQUIVALENTES. Nao existe contraexemplo no producto BFS da Fase 1. "
                    f"Transformacao: {segundo.transformation_id}."
                ),
                rubric="Afirmar equivalencia e justificar pela ausencia de contraexemplo verificada.",
                metadata={
                    "afds": [_copia(primeiro.afd.documento_original), _copia(segundo.afd.documento_original)],
                    "transformacao": segundo.transformation_id,
                    "equivalente": True,
                },
                provenance={
                    "papel": "par_eq",
                    "origem": _proveniencia(primeiro, "eq_base"),
                    "derivado": _proveniencia(segundo, "eq_derivado"),
                },
            )
        )
    return registros


def tarefas_conceituais(instancias: list[InstanciaCatalogo]) -> list[dict[str, Any]]:
    registros: list[dict[str, Any]] = []
    for instancia in sorted(instancias, key=lambda item: item.instance_id):
        familia = obter_familia(instancia.family_id)
        parametros_texto = ", ".join(f"{chave}={valor}" for chave, valor in sorted(instancia.values.items()))
        descricao = (
            f"{familia.nome}. {familia.justificativa} Restricoes: {familia.restricoes}. "
            f"Parametros: {parametros_texto}. Alfabeto: {','.join(sorted(instancia.alphabet))}."
        )
        for codigo in ("CC1", "CC2", "CC3", "CC4", "CC5", "CC6"):
            registros.append(
                _registro(
                    task_id=f"F3-CC-{codigo}-{instancia.instance_id}",
                    task_category="conceitual_sem_afd",
                    split="test_conceptual",
                    family_id=instancia.family_id,
                    instance_id=instancia.instance_id,
                    parent_instance_id=None,
                    realization_id=None,
                    variant_id=None,
                    transformation_id=None,
                    task_code=codigo,
                    source_ids=[instancia.instance_id],
                    prompt=f"{codigo}. Instancia {instancia.instance_id}. {descricao} Responda no formato conceitual correspondente.",
                    reference_answer=f"{codigo}: {CC_RUBRICAS[codigo]} {descricao}",
                    rubric=CC_RUBRICAS[codigo] + " Sem AFD, estados, transicoes ou simulacao.",
                    metadata={
                        "concept_instance_id": instancia.instance_id,
                        "parametros": _copia(instancia.values),
                        "alfabeto": list(instancia.alphabet),
                        "restricoes": familia.restricoes,
                        "justificativa": familia.justificativa,
                        "sem_afd": True,
                    },
                    provenance={
                        "papel": "instancia_conceitual_reservada",
                        "family_id": instancia.family_id,
                        "instance_id": instancia.instance_id,
                        "alternativa": "B",
                    },
                )
            )
    return registros


def _carregar_fundamentos(caminho: Path = CAMINHO_CATALOGO) -> dict[str, dict[str, Any]]:
    texto = caminho.read_text(encoding="utf-8")
    fundamentos: dict[str, dict[str, Any]] = {}
    for linha in texto.splitlines():
        encontrado = re.match(r"^\| (FND\d\d) \|(.+)\|$", linha)
        if not encontrado:
            continue
        celulas = [parte.strip() for parte in linha.split("|")[1:-1]]
        if len(celulas) != 6:
            continue
        atomo = celulas[0]
        fundamentos[atomo] = {
            "q1": celulas[1],
            "q2": celulas[2],
            "q3": celulas[3],
            "q4": celulas[4],
            "criterio": celulas[5],
        }
    for bloco in re.split(r"(?=^### FND\d\d —)", texto, flags=re.M):
        cabecalho = re.match(r"^### (FND\d\d) — (.+)$", bloco, flags=re.M)
        if not cabecalho:
            continue
        atomo = cabecalho.group(1)
        if atomo not in fundamentos:
            continue
        definicao = re.search(r"^- \*\*Definição conceitual:\*\* (.+)$", bloco, re.M)
        esperado = re.search(r"^- \*\*Deve demonstrar:\*\* (.+)$", bloco, re.M)
        fundamentos[atomo]["nome"] = cabecalho.group(2)
        fundamentos[atomo]["definicao"] = definicao.group(1) if definicao else ""
        fundamentos[atomo]["esperado"] = esperado.group(1) if esperado else ""
    if len(fundamentos) != 23:
        raise RuntimeError(f"Catalogo com {len(fundamentos)} fundamentos, esperado 23")
    return fundamentos


def tarefas_fundamentos(caminho: Path = CAMINHO_CATALOGO) -> list[dict[str, Any]]:
    fundamentos = _carregar_fundamentos(caminho)
    splits = mapa_splits_fundamentos()
    registros: list[dict[str, Any]] = []
    for atomo, dados in sorted(fundamentos.items()):
        for indice, codigo in enumerate(("Q1", "Q2", "Q3", "Q4"), start=1):
            registros.append(
                _registro(
                    task_id=f"F3-FND-{atomo}-{codigo}",
                    task_category="fundamento",
                    split=splits[atomo],
                    family_id="FND",
                    instance_id=atomo,
                    parent_instance_id=None,
                    realization_id=None,
                    variant_id=None,
                    transformation_id=None,
                    task_code=f"FND{indice}",
                    source_ids=[atomo],
                    prompt=f"{atomo} — {dados['nome']} — {codigo}: {dados[f'q{indice}']}",
                    reference_answer=(
                        f"{dados['definicao']} Conteudo esperado: {dados['esperado']}."
                    ),
                    rubric=f"{dados['criterio']} Sem AFD concreto.",
                    metadata={
                        "fundamento_id": atomo,
                        "nome": dados["nome"],
                        "definicao": dados["definicao"],
                        "esperado": dados["esperado"],
                        "formulacao": dados[f"q{indice}"],
                        "criterio": dados["criterio"],
                    },
                    provenance={
                        "papel": "fundamento",
                        "catalogo": "docs/proposta_catalogo_fundamentos_v4.md",
                        "fundamento_id": atomo,
                        "formato": codigo,
                    },
                )
            )
    return registros


def _primeira(doc: dict[str, Any]) -> dict[str, Any]:
    return doc["delta"][0]


def _nao_determinismo(doc: dict[str, Any]) -> None:
    transicao = _primeira(doc)
    destino = transicao["to"]
    alternativo = next((estado for estado in sorted(doc["Q"]) if estado != destino), None)
    if alternativo is None:
        raise ValueError("NAO_DETERMINISMO exige AFD-base com pelo menos dois estados")
    doc["delta"].append({
        "from": transicao["from"],
        "symbol": transicao["symbol"],
        "to": alternativo,
    })
    doc["claimed_transition_count"] = len(doc["delta"])


def _origem_invalida(doc: dict[str, Any]) -> None:
    original = dict(_primeira(doc))
    invalida = dict(original)
    invalida["from"] = "q_inexistente"
    doc["delta"][0] = invalida
    doc["delta"].insert(0, original)
    doc["claimed_transition_count"] = len(doc["delta"])


def _simbolo_invalido(doc: dict[str, Any]) -> None:
    original = dict(_primeira(doc))
    invalida = dict(original)
    invalida["symbol"] = "Z"
    doc["delta"][0] = invalida
    doc["delta"].insert(0, original)
    doc["claimed_transition_count"] = len(doc["delta"])


def _mutadores() -> dict[str, Callable[[dict[str, Any]], None]]:
    def ausentes(doc: dict[str, Any]) -> None:
        doc["delta"].pop(0)
        doc["claimed_transition_count"] = len(doc["delta"])

    return {
        "ESTADOS_VAZIO": lambda doc: doc.update({
            "Q": [], "Q0": [], "F": [], "delta": [],
            "epsilon_transitions": [], "claimed_transition_count": 0,
            "kind": "invalid_structure",
        }),
        "ALFABETO_VAZIO": lambda doc: doc.update({
            "Sigma": [], "delta": [], "claimed_transition_count": 0,
        }),
        "ESTADO_INICIAL_AUSENTE": lambda doc: doc.__setitem__("Q0", []),
        "MULTIPLOS_ESTADOS_INICIAIS": lambda doc: doc.__setitem__(
            "Q0", [doc["Q0"][0], doc["Q"][1]] if len(doc["Q"]) > 1 else [doc["Q0"][0], doc["Q0"][0]]
        ),
        "ESTADO_INICIAL_FORA_DE_Q": lambda doc: doc.__setitem__("Q0", ["q_inexistente"]),
        "ESTADO_FINAL_FORA_DE_Q": lambda doc: doc.__setitem__("F", ["q_inexistente"]),
        "TRANSICAO_EPSILON": lambda doc: doc["epsilon_transitions"].append(
            {"from": doc["Q"][0], "to": doc["Q"][-1]}
        ),
        "TRANSICAO_ORIGEM_INVALIDA": _origem_invalida,
        "TRANSICAO_DESTINO_INVALIDO": lambda doc: _primeira(doc).__setitem__("to", "q_inexistente"),
        "SIMBOLO_FORA_DO_ALFABETO": _simbolo_invalido,
        "NAO_DETERMINISMO": _nao_determinismo,
        "TRANSICAO_AUSENTE": ausentes,
    }


def _erros_secundarios(documento: dict[str, Any], codigo: str) -> list[str]:
    diagnosticos = validar_estrutura(documento)
    return sorted(set(item.codigo for item in diagnosticos.erros) - {codigo})


def tarefas_erros(
    regulares: list[Realizacao], auxiliares: list[Realizacao]
) -> tuple[list[dict[str, Any]], int]:
    registros: list[dict[str, Any]] = []
    pools: dict[str, list[Realizacao]] = {}
    for split in ("train", "validation", "test_structural"):
        pools[split] = [item for item in regulares if item.split == split]
        if len(pools[split]) < 2:
            raise RuntimeError(f"Pool de erros insuficiente em {split}")
    pools["test_conceptual"] = sorted(auxiliares, key=lambda item: item.instance_id)
    quantidades = {"train": 8, "validation": 2, "test_structural": 2, "test_conceptual": 2}
    mutadores = _mutadores()
    k = 0
    for tipo in TIPOS_ERRO:
        codigo = tipo["codigo"]
        mutador = mutadores[codigo]
        for split, quantidade in quantidades.items():
            pool = pools[split]
            if codigo == "NAO_DETERMINISMO":
                pool = [item for item in pool if len(item.afd.Q) >= 2]
            if len(pool) < quantidade:
                raise RuntimeError(f"Pool insuficiente para {codigo} em {split}")
            for indice in range(quantidade):
                fonte = None
                documento = None
                for deslocamento in range(len(pool)):
                    candidato = pool[(indice + TIPOS_ERRO.index(tipo) + deslocamento) % len(pool)]
                    tentativa = _copia(candidato.afd.documento_original)
                    try:
                        mutador(tentativa)
                    except ValueError:
                        continue
                    diagnosticos_tentativa = validar_estrutura(tentativa)
                    if codigo not in diagnosticos_tentativa.codigos():
                        continue
                    if _erros_secundarios(tentativa, codigo):
                        continue
                    fonte, documento = candidato, tentativa
                    break
                if fonte is None or documento is None:
                    raise RuntimeError(
                        f"Nao foi possivel isolar {codigo} em {split} sem erros secundarios"
                    )
                diagnosticos = validar_estrutura(documento)
                mensagem = next(item.mensagem for item in diagnosticos.itens if item.codigo == codigo)
                secundarios = _erros_secundarios(documento, codigo)
                referencia = (
                    fonte.realization_id if fonte.natureza == "aux_erro" else fonte.instance_id
                )
                task_id = f"F3-ERR-{codigo}-{split}-{indice + 1}"
                registros.append(
                    _registro(
                        task_id=task_id,
                        task_category="portador_erro",
                        split=split,
                        family_id=fonte.family_id,
                        instance_id=fonte.instance_id,
                        parent_instance_id=None,
                        realization_id=None,
                        variant_id="INVALIDO",
                        transformation_id=None,
                        task_code=f"ERR_{codigo}",
                        source_ids=[referencia],
                        prompt=(
                            f"Diagnostique o documento afd-v4-1 a seguir. Identifique o erro principal, "
                            f"explique o conceito violado, descreva a consequencia e proponha a correcao. "
                            f"Documento: {json.dumps(documento, ensure_ascii=False, sort_keys=True, separators=(',', ':'))}"
                        ),
                        reference_answer=(
                            f"Erro {codigo}: {mensagem}. Evidencia: o verificador estrutural da Fase 1 "
                            f"emitiu {codigo}. Consequencia: {tipo['conceito']}. "
                            f"Erros secundarios: {secundarios or 'nenhum'}. Correcao: {tipo['correcao']}"
                        ),
                        rubric=(
                            f"Identificar {codigo}, citar evidencia concreta, explicar {tipo['conceito']}, "
                            f"declarar erros secundarios ({secundarios or 'nenhum'}) e propor correcao valida."
                        ),
                        metadata={
                            "erro_codigo": codigo,
                            "diagnostico": mensagem,
                            "conceito": tipo["conceito"],
                            "erros_secundarios": secundarios,
                            "documento_invalido": documento,
                            "documento_corrigido": _copia(fonte.afd.documento_original),
                            "fallback": False,
                            "referencia_origem": referencia,
                            "natureza_origem": fonte.natureza,
                        },
                        provenance={
                            "papel": "portador_erro",
                            "origem": referencia,
                            "natureza_origem": fonte.natureza,
                            "origem_split": fonte.split,
                            "regra": "mutacao_isolada_a_partir_de_documento_valido",
                        },
                    )
                )
    return registros, k


PARES_COMPOSTOS: tuple[tuple[str, str], ...] = (
    ("F01", "F02"),
    ("F04", "F05"),
    ("F06", "F07"),
    ("F08", "F09"),
    ("F02", "F04"),
    ("F05", "F06"),
    ("F07", "F08"),
    ("F09", "F01"),
)


def tarefas_compostas(realizacoes: list[Realizacao]) -> list[dict[str, Any]]:
    estruturais = [item for item in realizacoes if item.split == "test_structural"]
    if not estruturais:
        raise RuntimeError("Sem realizacoes para compostos")
    registros: list[dict[str, Any]] = []
    codigos = (
        "COMP_DEFINICAO",
        "COMP_ALFABETO",
        "COMP_FAMILIA",
        "COMP_PARAMETROS",
        "COMP_ESTRUTURA",
        "COMP_REGULARIDADE",
    )
    for indice, (esquerda_id, direita_id) in enumerate(PARES_COMPOSTOS):
        primeira = next(item for item in estruturais if item.family_id == esquerda_id)
        segunda = next(item for item in estruturais if item.family_id == direita_id)
        def1 = _definicao_instancia(primeira.family_id, primeira.afd)
        def2 = _definicao_instancia(segunda.family_id, segunda.afd)
        alfa1 = ",".join(sorted(primeira.afd.Sigma))
        alfa2 = ",".join(sorted(segunda.afd.Sigma))
        contexto = (
            f"Instancia A ({primeira.instance_id}): {def1}\n"
            f"Instancia B ({segunda.instance_id}): {def2}\n"
            f"Operacao semantica: comparacao conceitual das duas descricoes, sem construir AFD composto "
            f"e sem operacoes booleanas."
        )
        pares_respostas = [
            (f"A = {def1}. B = {def2}.", "Comparar definicoes sem AFD."),
            (f"Alfabeto A = {{{alfa1}}}; alfabeto B = {{{alfa2}}}.", "Comparar alfabetos declarados."),
            (f"Familias de origem: {primeira.family_id} (A) e {segunda.family_id} (B).", "Identificar familias sem combinacao booleana."),
            (f"Parametros A = {def1}; parametros B = {def2}.", "Comparar proveniencia dos parametros."),
            (f"Ambas possuem AFD-base valido; nenhum AFD composto e construido. A: {primeira.family_id}; B: {segunda.family_id}.", "Comparar em nivel conceitual."),
            ("Ambas as linguagens sao regulares por reconhecimento por AFD.", "Afirmar regularidade sem construir novo AFD."),
        ]
        prompts = [
            "Compare as definicoes semantica das duas instancias e destaque uma diferenca real.",
            "Compare os alfabetos das duas instancias e informe se coincidem.",
            "Identifique as familias de origem e relacione cada uma ao seu mecanismo semantico.",
            "Compare a proveniencia dos parametros das duas instancias.",
            "Compare as estruturas em nivel conceitual, sem construir AFD composto.",
            "Classifique a regularidade das linguagens envolvidas e justifique.",
        ]
        for codigo, prompt, (resposta, rubrica) in zip(codigos, prompts, pares_respostas):
            registros.append(
                _registro(
                    task_id=f"F3-COMP-{indice + 1:02d}-{codigo}",
                    task_category="composta",
                    split="test_structural",
                    family_id=f"{primeira.family_id}+{segunda.family_id}",
                    instance_id=None,
                    parent_instance_id=None,
                    realization_id=None,
                    variant_id=None,
                    transformation_id=None,
                    task_code=codigo,
                    source_ids=[primeira.instance_id, segunda.instance_id],
                    prompt=f"{contexto}\nPergunta: {prompt}",
                    reference_answer=resposta,
                    rubric=rubrica + " Sem operacoes booleanas ou construcao de AFD composto.",
                    metadata={
                        "operacao": "comparacao_semantica_sem_afd",
                        "operandos": [primeira.instance_id, segunda.instance_id],
                        "familias": [primeira.family_id, segunda.family_id],
                        "sem_f12": True,
                    },
                    provenance={
                        "papel": "instancia_composta",
                        "source_ids": [primeira.instance_id, segunda.instance_id],
                        "ordem": indice + 1,
                        "split": "test_structural",
                    },
                )
            )
    return registros
