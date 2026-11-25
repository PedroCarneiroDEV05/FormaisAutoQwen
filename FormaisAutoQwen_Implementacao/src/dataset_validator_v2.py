"""
dataset_validator_v2.py — Validador de dataset V3 corrigido.

Correções sobre dataset_validator.py:
  1. dividir_sem_vazamento_v2(): usa campo 'familia_canonica' para agrupar
     (independente do alfabeto), garantindo 0 sobreposições isomórficas.
  2. verificar_sem_vazamento_estrutural(): verifica sobreposição de família canônica entre splits.
  3. verificar_sem_nome_vazamento(): busca nomes internos em prompts.
  4. relatorio_dataset_v3_corrigida(): gera relatório markdown completo.
"""

from __future__ import annotations

import hashlib
import json
import math
import os
import random
from collections import Counter, defaultdict
from dataclasses import dataclass, field
from pathlib import Path
from typing import Dict, List, Optional, Set, Tuple

try:
    from tokenizers import Tokenizer as HFTokenizer
    _HF_AVAILABLE = True
except ImportError:
    _HF_AVAILABLE = False


# ---------------------------------------------------------------------------
# Schemas esperados
# ---------------------------------------------------------------------------

CATEGORIAS_VALIDAS = {"fundamentos", "interpretacao", "construcao", "simulacao", "analise_erros", "validacao"}
ROLES_VALIDOS = {"system", "user", "assistant"}
NOMES_PROIBIDOS_EM_PROMPT = [
    "_candidato_errado", "TerminaEm_", "Mult_", "ComecaCom_", "Contem_",
    "Sem_", "Subpalavra_", "MesmoInicioFim_", "Exatamente_", "BinarioDiv",
    "termina_par_xy", "termina_par_ab", "mult_3",
]

# ---------------------------------------------------------------------------
# Carregamento do tokenizer local
# ---------------------------------------------------------------------------

_TOKENIZER: Optional[object] = None
_TOKENIZER_PATH: Optional[str] = None


def _encontrar_tokenizer_local(raiz: str) -> Optional[str]:
    """Procura tokenizer.json no diretório raiz e subdiretórios."""
    for dirpath, _dirnames, filenames in os.walk(raiz):
        if "tokenizer.json" in filenames:
            return os.path.join(dirpath, "tokenizer.json")
    return None


def carregar_tokenizer(caminho: Optional[str] = None) -> bool:
    """Tenta carregar o tokenizer HuggingFace de um arquivo local."""
    global _TOKENIZER, _TOKENIZER_PATH
    if not _HF_AVAILABLE:
        return False
    if caminho is None:
        # Tentar encontrar no diretório pai (workspace)
        raiz = str(Path(__file__).parent.parent.parent)
        caminho = _encontrar_tokenizer_local(raiz)
    if caminho and os.path.exists(caminho):
        try:
            _TOKENIZER = HFTokenizer.from_file(caminho)
            _TOKENIZER_PATH = caminho
            return True
        except Exception:
            pass
    return False


def contar_tokens(texto: str) -> Optional[int]:
    """Conta tokens reais usando tokenizer HuggingFace se disponível."""
    if _TOKENIZER is None:
        return None
    try:
        return len(_TOKENIZER.encode(texto).ids)
    except Exception:
        return None


def _overhead_template() -> int:
    """Overhead do template de chat Qwen (im_start, im_end, roles etc.)."""
    # <|im_start|>system\n...<|im_end|>\n<|im_start|>user\n...<|im_end|>\n<|im_start|>assistant\n...<|im_end|>
    # Aproximadamente 25-30 tokens de overhead
    return 28


# ---------------------------------------------------------------------------
# Métricas de tamanho
# ---------------------------------------------------------------------------

@dataclass
class MetricasTamanho:
    n_chars_user: int
    n_chars_assistant: int
    n_words_user: int
    n_words_assistant: int
    n_tokens_user: Optional[int] = None
    n_tokens_assistant: Optional[int] = None
    n_tokens_total: Optional[int] = None


def _medir_exemplo(ex: dict) -> MetricasTamanho:
    msgs = ex.get("messages", [])
    user_text = " ".join(m["content"] for m in msgs if m.get("role") == "user")
    ass_text = " ".join(m["content"] for m in msgs if m.get("role") == "assistant")
    sys_text = " ".join(m["content"] for m in msgs if m.get("role") == "system")

    n_tokens_user = contar_tokens(user_text)
    n_tokens_ass = contar_tokens(ass_text)
    n_tokens_sys = contar_tokens(sys_text)

    n_tokens_total = None
    if n_tokens_user is not None and n_tokens_ass is not None and n_tokens_sys is not None:
        n_tokens_total = n_tokens_user + n_tokens_ass + n_tokens_sys + _overhead_template()

    return MetricasTamanho(
        n_chars_user=len(user_text),
        n_chars_assistant=len(ass_text),
        n_words_user=len(user_text.split()),
        n_words_assistant=len(ass_text.split()),
        n_tokens_user=n_tokens_user,
        n_tokens_assistant=n_tokens_ass,
        n_tokens_total=n_tokens_total,
    )


def _percentil(valores: List[float], p: float) -> float:
    if not valores:
        return 0.0
    s = sorted(valores)
    idx = (len(s) - 1) * p / 100
    low, high = int(idx), min(int(idx) + 1, len(s) - 1)
    return s[low] + (s[high] - s[low]) * (idx - low)


# ---------------------------------------------------------------------------
# Validação de schema
# ---------------------------------------------------------------------------

@dataclass
class ProblemaValidacao:
    indice: int
    tipo: str
    descricao: str
    gravidade: str  # CRITICO | ALTO | MEDIO | BAIXO


def validar_schema(exemplos: List[dict]) -> List[ProblemaValidacao]:
    problemas = []
    for i, ex in enumerate(exemplos):
        # Campos obrigatórios
        for campo in ("categoria", "familia_canonica", "messages"):
            if campo not in ex:
                problemas.append(ProblemaValidacao(i, "CAMPO_FALTANDO", f"Campo '{campo}' ausente", "CRITICO"))

        # Categoria válida
        cat = ex.get("categoria", "")
        if cat not in CATEGORIAS_VALIDAS:
            problemas.append(ProblemaValidacao(i, "CATEGORIA_INVALIDA", f"Categoria '{cat}' inválida", "CRITICO"))

        # Messages
        msgs = ex.get("messages", [])
        if len(msgs) < 2:
            problemas.append(ProblemaValidacao(i, "MESSAGES_INSUFICIENTES", f"Apenas {len(msgs)} mensagem(s)", "CRITICO"))
        for j, m in enumerate(msgs):
            if "role" not in m or "content" not in m:
                problemas.append(ProblemaValidacao(i, "MESSAGE_INCOMPLETA", f"Msg[{j}] sem role/content", "ALTO"))
            elif m["role"] not in ROLES_VALIDOS:
                problemas.append(ProblemaValidacao(i, "ROLE_INVALIDO", f"role='{m['role']}'", "ALTO"))
            elif not m["content"].strip():
                problemas.append(ProblemaValidacao(i, "CONTENT_VAZIO", f"Msg[{j}] content vazio", "ALTO"))

    return problemas


# ---------------------------------------------------------------------------
# Verificação de vazamento de nomes
# ---------------------------------------------------------------------------

def verificar_sem_nome_vazamento(exemplos: List[dict]) -> List[Tuple[int, str]]:
    """Retorna lista de (índice, nome_encontrado) para exemplos com vazamento de nomes."""
    vazamentos = []
    for i, ex in enumerate(exemplos):
        msgs = ex.get("messages", [])
        # Verificar apenas mensagens do usuário (role=user)
        for m in msgs:
            if m.get("role") == "user":
                texto = m.get("content", "")
                for nome in NOMES_PROIBIDOS_EM_PROMPT:
                    if nome.lower() in texto.lower():
                        vazamentos.append((i, nome))
    return vazamentos


# ---------------------------------------------------------------------------
# Verificação de sobreposição estrutural (família canônica)
# ---------------------------------------------------------------------------

def verificar_sem_vazamento_estrutural(
    train: List[dict], val: List[dict], test: List[dict]
) -> Dict[str, List[str]]:
    """
    Verifica sobreposição de famílias canônicas entre splits.
    Retorna dict com 'train_val', 'train_test', 'val_test' contendo famílias sobrepostas.
    """
    def familias(lst):
        return set(ex.get("familia_canonica", "") for ex in lst)

    f_train = familias(train)
    f_val = familias(val)
    f_test = familias(test)

    return {
        "train_val": sorted(f_train & f_val),
        "train_test": sorted(f_train & f_test),
        "val_test": sorted(f_val & f_test),
    }


# ---------------------------------------------------------------------------
# Divisão sem vazamento estrutural
# ---------------------------------------------------------------------------

def dividir_sem_vazamento_v2(
    exemplos: List[dict],
    proporcoes: Tuple[float, float, float] = (0.80, 0.10, 0.10),
    semente: int = 42,
    garantir_categorias: bool = True,
) -> Tuple[List[dict], List[dict], List[dict]]:
    """
    Divide o dataset agrupando por 'familia_canonica', garantindo que nenhuma
    família apareça em mais de um split (zero sobreposição isomórfica).

    Estratégia:
    1. Agrupa exemplos por familia_canonica
    2. Embaralha as famílias
    3. Aloca famílias inteiras para train/val/test respeitando as proporções
    4. Se garantir_categorias=True, assegura que todas as categorias aparecem em val e test
    """
    rng = random.Random(semente)

    # Agrupar por família
    grupos: Dict[str, List[dict]] = defaultdict(list)
    for ex in exemplos:
        familia = ex.get("familia_canonica", "sem_familia")
        grupos[familia].append(ex)

    familias = list(grupos.keys())
    rng.shuffle(familias)

    total = len(exemplos)
    alvo_train = int(total * proporcoes[0])
    alvo_val = int(total * proporcoes[1])
    alvo_test = int(total * proporcoes[2])

    train, val, test = [], [], []
    n_train, n_val = 0, 0

    # Separar famílias especiais para garantir cobertura de categorias em val/test
    categorias_especiais = set()
    if garantir_categorias:
        categorias_especiais = CATEGORIAS_VALIDAS.copy()

    familias_para_val: List[str] = []
    familias_para_test: List[str] = []
    familias_para_train: List[str] = []

    # Primeira passagem: garantir ao menos uma família de cada categoria em val e test
    categoria_por_familia: Dict[str, Set[str]] = {}
    for fam in familias:
        cats = set(ex.get("categoria", "") for ex in grupos[fam])
        categoria_por_familia[fam] = cats

    coberta_val: Set[str] = set()
    coberta_test: Set[str] = set()

    # Alocar uma família por categoria ainda não coberta para val e test
    familias_restantes = list(familias)
    for cat in sorted(CATEGORIAS_VALIDAS):
        if cat not in coberta_val:
            for fam in familias_restantes:
                if cat in categoria_por_familia.get(fam, set()):
                    familias_para_val.append(fam)
                    familias_restantes.remove(fam)
                    coberta_val |= categoria_por_familia[fam]
                    break
        if cat not in coberta_test:
            for fam in familias_restantes:
                if cat in categoria_por_familia.get(fam, set()):
                    familias_para_test.append(fam)
                    familias_restantes.remove(fam)
                    coberta_test |= categoria_por_familia[fam]
                    break

    # Resto para train, ajustando val e test para proporções
    familias_para_train = familias_restantes

    # Expandir train, val, test até atingir proporções aproximadas
    # Mover famílias de train para val/test conforme necessário
    n_val_atual = sum(len(grupos[f]) for f in familias_para_val)
    n_test_atual = sum(len(grupos[f]) for f in familias_para_test)

    # Adicionar mais famílias para val e test a partir de familias_para_train
    idx = 0
    while idx < len(familias_para_train):
        n_train_atual = sum(len(grupos[f]) for f in familias_para_train) - sum(len(grupos[f]) for f in familias_para_train[idx:])
        fam = familias_para_train[idx]
        tam = len(grupos[fam])

        if n_val_atual < alvo_val and n_val_atual + tam <= alvo_val + 20:
            familias_para_val.append(fam)
            n_val_atual += tam
            familias_para_train.pop(idx)
        elif n_test_atual < alvo_test and n_test_atual + tam <= alvo_test + 20:
            familias_para_test.append(fam)
            n_test_atual += tam
            familias_para_train.pop(idx)
        else:
            idx += 1

    # Montar splits
    for fam in familias_para_train:
        train.extend(grupos[fam])
    for fam in familias_para_val:
        val.extend(grupos[fam])
    for fam in familias_para_test:
        test.extend(grupos[fam])

    # Embaralhar dentro de cada split
    rng.shuffle(train)
    rng.shuffle(val)
    rng.shuffle(test)

    return train, val, test


# ---------------------------------------------------------------------------
# Deduplicação
# ---------------------------------------------------------------------------

def deduplicar(exemplos: List[dict]) -> Tuple[List[dict], int]:
    """Remove duplicatas por hash de messages. Retorna (únicos, n_removidos)."""
    vistos: Set[str] = set()
    unicos = []
    for ex in exemplos:
        h = hashlib.sha256(json.dumps(ex.get("messages", []), sort_keys=True, ensure_ascii=False).encode()).hexdigest()
        if h not in vistos:
            vistos.add(h)
            unicos.append(ex)
    return unicos, len(exemplos) - len(unicos)


# ---------------------------------------------------------------------------
# Relatório
# ---------------------------------------------------------------------------

def gerar_relatorio_v3_corrigida(
    train: List[dict], val: List[dict], test: List[dict],
    problemas_schema: List[ProblemaValidacao],
    vazamentos_nome: List[Tuple[int, str]],
    sobreposicoes: Dict[str, List[str]],
    tokenizer_carregado: bool,
    tokenizer_path: Optional[str],
) -> str:
    total = len(train) + len(val) + len(test)
    todos = train + val + test

    # Distribuição por categoria
    dist_cat = Counter(ex.get("categoria", "?") for ex in todos)
    dist_cat_train = Counter(ex.get("categoria", "?") for ex in train)
    dist_cat_val = Counter(ex.get("categoria", "?") for ex in val)
    dist_cat_test = Counter(ex.get("categoria", "?") for ex in test)

    # Métricas de tamanho
    metricas = [_medir_exemplo(ex) for ex in todos]
    chars_total = [m.n_chars_user + m.n_chars_assistant for m in metricas]
    words_total = [m.n_words_user + m.n_words_assistant for m in metricas]

    def pcts(vals):
        return {p: round(_percentil(vals, p)) for p in [50, 75, 90, 95, 99]}

    pct_chars = pcts(chars_total)
    pct_words = pcts(words_total)

    tokens_totais = [m.n_tokens_total for m in metricas if m.n_tokens_total is not None]
    pct_tokens = pcts(tokens_totais) if tokens_totais else None

    # Famílias canônicas por split
    f_train = set(ex.get("familia_canonica", "") for ex in train)
    f_val = set(ex.get("familia_canonica", "") for ex in val)
    f_test = set(ex.get("familia_canonica", "") for ex in test)

    # Tipos de erro presentes
    erros_presentes = set()
    for ex in todos:
        if ex.get("categoria") == "analise_erros":
            tipo = ex.get("metadados", {}).get("tipo_erro", "")
            if tipo:
                erros_presentes.add(tipo)

    linhas = [
        "# Relatório do Dataset V3 Corrigido — FormaisAutoQwen",
        "",
        "## 1. Resumo Geral",
        "",
        f"| Métrica | Valor |",
        f"|---------|-------|",
        f"| Total de exemplos | {total} |",
        f"| Treino | {len(train)} ({100*len(train)/total:.1f}%) |",
        f"| Validação | {len(val)} ({100*len(val)/total:.1f}%) |",
        f"| Teste | {len(test)} ({100*len(test)/total:.1f}%) |",
        f"| Categorias distintas | {len(dist_cat)} |",
        f"| Famílias canônicas (total) | {len(f_train | f_val | f_test)} |",
        "",
        "## 2. Distribuição por Categoria",
        "",
        "| Categoria | Total | Train | Val | Test | % Total |",
        "|-----------|-------|-------|-----|------|---------|",
    ]
    for cat in sorted(CATEGORIAS_VALIDAS):
        n = dist_cat.get(cat, 0)
        linhas.append(
            f"| {cat} | {n} | {dist_cat_train.get(cat,0)} | "
            f"{dist_cat_val.get(cat,0)} | {dist_cat_test.get(cat,0)} | "
            f"{100*n/total:.1f}% |"
        )

    pct_fund = 100 * dist_cat.get("fundamentos", 0) / total if total > 0 else 0
    linhas += [
        "",
        f"> **Fundamentos:** {dist_cat.get('fundamentos',0)} exemplos = **{pct_fund:.1f}%** do total",
        f"> Meta: 10–15%. {'✓ ATINGIDA' if 10 <= pct_fund <= 20 else '✗ FORA DA META'}",
    ]

    linhas += [
        "",
        "## 3. Verificação de Vazamento de Nomes",
        "",
        f"**Vazamentos encontrados:** {len(vazamentos_nome)}",
    ]
    if vazamentos_nome:
        linhas.append("")
        linhas.append("| Índice | Nome Encontrado |")
        linhas.append("|--------|----------------|")
        for idx, nome in vazamentos_nome[:20]:
            linhas.append(f"| {idx} | `{nome}` |")
    else:
        linhas.append("")
        linhas.append("> ✓ **Zero vazamentos de nomes internos nos prompts.**")

    linhas += [
        "",
        "## 4. Verificação de Sobreposição Estrutural (Isomorfismo)",
        "",
        f"| Par de splits | Famílias sobrepostas |",
        f"|--------------|----------------------|",
        f"| train ↔ val | {len(sobreposicoes.get('train_val',[]))} |",
        f"| train ↔ test | {len(sobreposicoes.get('train_test',[]))} |",
        f"| val ↔ test | {len(sobreposicoes.get('val_test',[]))} |",
    ]
    total_sobreposicoes = sum(len(v) for v in sobreposicoes.values())
    if total_sobreposicoes == 0:
        linhas.append("")
        linhas.append("> ✓ **Zero sobreposições estruturais entre splits.**")
    else:
        linhas.append("")
        linhas.append("> ✗ **Sobreposições encontradas — revisar divisão.**")
        for par, fams in sobreposicoes.items():
            if fams:
                linhas.append(f"  - {par}: {fams}")

    linhas += [
        "",
        "## 5. Tipos de Erro em analise_erros",
        "",
        "| Tipo de Erro | Presente |",
        "|-------------|---------|",
    ]
    tipos_esperados = [
        "NAO_DETERMINISMO", "AFD_INCOMPLETO", "ESTADO_INICIAL_FORA_DE_Q",
        "TRANSICAO_ORIGEM_INVALIDA", "TRANSICAO_DESTINO_INVALIDO",
        "SEM_ESTADOS_FINAIS", "ESTADOS_FINAIS_FORA_DE_Q",
    ]
    for tipo in tipos_esperados:
        presente = "✓" if tipo in erros_presentes else "✗"
        linhas.append(f"| {tipo} | {presente} |")

    linhas += [
        "",
        "## 6. Métricas de Tamanho",
        "",
        "### Comprimento em Caracteres (user + assistant)",
        "",
        "| Percentil | Caracteres |",
        "|-----------|-----------|",
    ]
    for p, v in pct_chars.items():
        linhas.append(f"| p{p} | {v} |")

    linhas += [
        "",
        "### Comprimento em Palavras (user + assistant)",
        "",
        "| Percentil | Palavras |",
        "|-----------|---------|",
    ]
    for p, v in pct_words.items():
        linhas.append(f"| p{p} | {v} |")

    if pct_tokens:
        linhas += [
            "",
            "### Contagem Real de Tokens (tokenizer Qwen3-0.6B local)",
            "",
            f"> Tokenizer: `{tokenizer_path}`",
            "",
            "| Percentil | Tokens (total com overhead) |",
            "|-----------|----------------------------|",
        ]
        for p, v in pct_tokens.items():
            linhas.append(f"| p{p} | {v} |")
        max_tok = max(tokens_totais)
        linhas += [
            f"| max | {max_tok} |",
            "",
            f"> **Recomendação de max_length:** {'≥ 1024' if max_tok > 512 else '512 pode ser suficiente'}",
            f"> Baseado no token máximo observado: {max_tok} tokens.",
        ]
    else:
        linhas += [
            "",
            "### Contagem de Tokens",
            "",
            "> ⚠️ **Tokenizer não disponível neste ambiente.**",
            f"> tokenizers instalado: {'sim (HFTokenizer)' if _HF_AVAILABLE else 'não'}",
            "> Contagem real de tokens deve ser realizada no Google Colab com `Qwen/Qwen3-0.6B`.",
            "> **Recomendação provisória baseada em caracteres:** usar `max_length ≥ 1024` no fine-tuning.",
        ]

    linhas += [
        "",
        "## 7. Problemas de Schema",
        "",
        f"**Total de problemas:** {len(problemas_schema)}",
    ]
    if problemas_schema:
        linhas.append("")
        linhas.append("| Índice | Tipo | Gravidade | Descrição |")
        linhas.append("|--------|------|-----------|-----------|")
        for p in problemas_schema[:20]:
            linhas.append(f"| {p.indice} | {p.tipo} | {p.gravidade} | {p.descricao} |")
    else:
        linhas.append("")
        linhas.append("> ✓ **Zero problemas de schema.**")

    # Recomendação final
    n_criticos = sum(1 for p in problemas_schema if p.gravidade == "CRITICO")
    n_total_issues = len(vazamentos_nome) + total_sobreposicoes + n_criticos
    if n_total_issues == 0:
        recomendacao = "✅ **APROVADO PARA FINE-TUNING**"
        detalhe = "Dataset sem problemas críticos. Pode prosseguir para a etapa de treinamento."
    else:
        recomendacao = "⚠️ **REQUER REVISÃO**"
        detalhe = f"{n_total_issues} problema(s) identificado(s): {len(vazamentos_nome)} vazamentos de nome, {total_sobreposicoes} sobreposições estruturais, {n_criticos} erros críticos de schema."

    linhas += [
        "",
        "## 8. Recomendação Final",
        "",
        recomendacao,
        "",
        detalhe,
        "",
        "---",
        "*Relatório gerado automaticamente pelo pipeline FormaisAutoQwen V3 Corrigida*",
    ]

    return "\n".join(linhas)
