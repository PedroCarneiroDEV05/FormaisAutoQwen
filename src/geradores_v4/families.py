"""Catalogo canonico das familias semanticas da V4.

Fonte unica de verdade para status, parametros permissiveis e variantes
estruturais. Familias reservadas aparecem no catalogo, mas nao possuem
construtor nesta fase.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Literal

StatusFamilia = Literal["liberada", "reservada"]


@dataclass(frozen=True)
class Familia:
    codigo: str
    nome: str
    status: StatusFamilia
    parametros: tuple[str, ...]
    admite_parcial: bool
    variantes: tuple[str, ...]
    restricoes: str
    justificativa: str


FAMILIAS: tuple[Familia, ...] = (
    Familia(
        "F01", "Linguagens limite", "liberada",
        ("variant", "alphabet"), True,
        ("V0", "V1", "V2", "V3", "V4"),
        "variant in {empty, sigma_star, epsilon, sigma_plus}; Σ nao vazio",
        "Casos-limite de aceitacao, inclusive palavra vazia e F vazio.",
    ),
    Familia(
        "F02", "Comprimento modulo m", "liberada",
        ("m", "k", "alphabet"), False,
        ("V0", "V1", "V4"),
        "m in {2,3}; k in 0..m-1; Σ nao vazio",
        "Contador de posicao independente do simbolo.",
    ),
    Familia(
        "F03", "Comprimento limitado", "reservada",
        ("n", "operator", "alphabet"), True,
        ("V0", "V1", "V2", "V3", "V4"),
        "n in {2,3}; operador em {le, eq, ge}",
        "Mecanismo de saturacao por comprimento, ausente no treino.",
    ),
    Familia(
        "F04", "Contagem de simbolo modulo m", "liberada",
        ("m", "k", "symbol", "alphabet"), False,
        ("V0", "V1", "V4"),
        "m in {2,3}; k in 0..m-1; symbol in Σ; |Σ| >= 2",
        "Contador seletivo por simbolo; distinto de comprimento.",
    ),
    Familia(
        "F05", "Limiar de contagem", "liberada",
        ("n", "operator", "symbol", "alphabet"), True,
        ("V0", "V1", "V2", "V3", "V4"),
        "n in 1..3; operador em {eq, ge, le}; symbol in Σ; |Σ| >= 2",
        "Contador com saturacao, distinto de modulo.",
    ),
    Familia(
        "F06", "Prefixo fixo", "liberada",
        ("u", "alphabet"), True,
        ("V0", "V1", "V2", "V3", "V4"),
        "1 <= |u| <= 3; todos os simbolos de u pertencem a Σ",
        "Verificacao posicional inicial com aceitacao absorvente.",
    ),
    Familia(
        "F07", "Sufixo fixo", "liberada",
        ("u", "alphabet"), False,
        ("V0", "V1", "V4"),
        "1 <= |u| <= 3; todos os simbolos de u pertencem a Σ",
        "Memoria dos ultimos simbolos; sem estado morto.",
    ),
    Familia(
        "F08", "Contem subcadeia", "liberada",
        ("u", "alphabet"), False,
        ("V0", "V1", "V4"),
        "2 <= |u| <= 3; todos os simbolos de u pertencem a Σ",
        "Deteccao de subcadeia com aceitacao absorvente.",
    ),
    Familia(
        "F09", "Evita subcadeia", "liberada",
        ("u", "alphabet"), True,
        ("V0", "V1", "V2", "V3", "V4"),
        "2 <= |u| <= 3; todos os simbolos de u pertencem a Σ",
        "Monitor de evitacao com rejeicao absorvente.",
    ),
    Familia(
        "F10", "Posicao fixa", "reservada",
        ("i", "direction", "symbol", "alphabet"), True,
        ("V0", "V1", "V2", "V3", "V4"),
        "i in {2,3}; direction in {start,end}; |Σ| >= 2",
        "Indice absoluto; subtipo inicio admite parcial, fim nao.",
    ),
    Familia(
        "F11", "Repeticao exata de bloco", "reservada",
        ("u", "alphabet"), True,
        ("V0", "V1", "V2", "V3", "V4"),
        "2 <= |u| <= 3; u com pelo menos dois simbolos distintos",
        "Periodicidade ordenada, distinta de contagem modular.",
    ),
    Familia(
        "F12", "Combinacao booleana", "reservada",
        ("operator", "left", "right", "alphabet"), True,
        ("V0", "V1", "V4"),
        "operador em {and,or,not}; operandos de familias liberadas",
        "Composicionalidade, ausente no treino.",
    ),
)

_POR_CODIGO = {familia.codigo: familia for familia in FAMILIAS}


def obter_familia(codigo: str) -> Familia:
    """Retorna a familia pelo codigo ou levanta erro."""
    if codigo not in _POR_CODIGO:
        raise KeyError(f"Familia desconhecida: {codigo}")
    return _POR_CODIGO[codigo]


def familias_liberadas() -> tuple[Familia, ...]:
    return tuple(f for f in FAMILIAS if f.status == "liberada")


def familias_reservadas() -> tuple[Familia, ...]:
    return tuple(f for f in FAMILIAS if f.status == "reservada")
