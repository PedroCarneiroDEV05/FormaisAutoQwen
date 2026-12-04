"""Conferencia aritmetica do planejamento V4, sem gerar datasets."""

from __future__ import annotations

from dataclasses import dataclass

from .families import FAMILIAS, familias_liberadas, familias_reservadas

QUANTITATIVOS_APROVADOS = {
    "familias_total": 12,
    "familias_liberadas": 8,
    "familias_reservadas": 4,
    "instancias_semanticas": 128,
    "realizacoes": 112,
    "realizacoes_regulares": 96,
    "realizacoes_eq": 16,
    "pares_equivalencia": 8,
    "tarefas_automatos": 728,
    "tarefas_fundamentos": 92,
    "tarefas_erros_planejadas": 168,
    "tarefas_compostas": 48,
    "total_principal": 988,
    "total_geral_condicional": 1036,
}


@dataclass(frozen=True)
class ResultadoPlanejamento:
    coerente: bool
    calculos: dict[str, int]
    mensagens: tuple[str, ...]


def verificar_quantitativos_plan() -> ResultadoPlanejamento:
    """Recalcula os quantitativos aprovados a partir das regras do plano."""
    mensagens: list[str] = []
    calculos: dict[str, int] = {}

    liberadas = familias_liberadas()
    reservadas = familias_reservadas()
    calculos["familias_total"] = len(FAMILIAS)
    calculos["familias_liberadas"] = len(liberadas)
    calculos["familias_reservadas"] = len(reservadas)

    instancias_liberadas = len(liberadas) * 13
    instancias_reservadas = len(reservadas) * 6
    calculos["instancias_semanticas"] = instancias_liberadas + instancias_reservadas
    calculos["instancias_liberadas"] = instancias_liberadas
    calculos["instancias_reservadas"] = instancias_reservadas

    # Alternativa B: instancias reservadas sao conceituais e nao geram AFDs.
    realizacoes_regulares = len(liberadas) * 12
    realizacoes_eq = len(liberadas) * 2
    calculos["realizacoes_regulares"] = realizacoes_regulares
    calculos["realizacoes_eq"] = realizacoes_eq
    calculos["realizacoes"] = realizacoes_regulares + realizacoes_eq
    calculos["pares_equivalencia"] = len(liberadas)

    tarefas_regulares = calculos["realizacoes_regulares"] * 6
    calculos["tarefas_regulares"] = tarefas_regulares
    calculos["tarefas_conceituais"] = len(reservadas) * 6 * 6
    calculos["tarefas_automatos"] = (
        tarefas_regulares + calculos["pares_equivalencia"] + calculos["tarefas_conceituais"]
    )
    # FND22 foi removido por decisao de escopo.
    calculos["tarefas_fundamentos"] = 23 * 4
    calculos["tarefas_erros_planejadas"] = 12 * (8 + 2 + 2 + 2)
    calculos["tarefas_compostas"] = 8 * 6

    total_principal = (
        calculos["tarefas_automatos"]
        + calculos["tarefas_fundamentos"]
        + calculos["tarefas_erros_planejadas"]
    )
    calculos["total_principal"] = total_principal
    calculos["total_geral_condicional"] = total_principal + calculos["tarefas_compostas"]

    for chave, esperado in QUANTITATIVOS_APROVADOS.items():
        if calculos.get(chave) != esperado:
            mensagens.append(
                f"{chave}: calculado {calculos.get(chave)}, planejado {esperado}"
            )

    if {familia.codigo for familia in reservadas} != {"F03", "F10", "F11", "F12"}:
        mensagens.append("Conjunto de familias reservadas divergente do planejamento")

    return ResultadoPlanejamento(not mensagens, calculos, tuple(mensagens))
