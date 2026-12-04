"""Integracao obrigatoria com os verificadores aprovados na Fase 1."""

from __future__ import annotations

from typing import Any

from src.verificadores_v4 import (
    AFDCanonico,
    afds_equivalentes,
    validar_documento,
    validar_estrutura,
    verificar_t1,
    verificar_t2a,
    verificar_t2b,
    verificar_t3,
    verificar_t4,
)

_VERIFICADORES = {
    "T1": verificar_t1,
    "T2a": verificar_t2a,
    "T2b": verificar_t2b,
    "T3": verificar_t3,
    "T4": verificar_t4,
}


def diagnosticar_afd_gerado(
    afd: AFDCanonico, referencia: AFDCanonico | None = None
) -> dict[str, bool]:
    """Executa verificacoes da Fase 1 sem levantar excecao."""
    documentos_ok = not validar_documento(afd.documento_original)
    estrutura_ok = validar_estrutura(afd).valido
    # Normalizacao explicita, sem mutar o AFD recebido: AFDCanonico.normalizar()
    # retorna novo objeto. A verificacao usa os campos do objeto normalizado,
    # nao documento_original, porque a Fase 1 ancora validar_estrutura nesse
    # documento historico.
    norma = afd.normalizar()
    normalizacao_ok = norma.convention == "total" and all(
        (estado, simbolo) in norma.delta
        for estado in norma.Q
        for simbolo in norma.Sigma
    )
    resultados: dict[str, bool] = {
        "schema_e_envelope": documentos_ok,
        "estrutura_formal": estrutura_ok,
        "normalizacao_total": normalizacao_ok,
    }
    if referencia is not None:
        equivalente, _ = afds_equivalentes(afd, referencia)
        resultados["equivalencia_referencia"] = equivalente
    return resultados


def validar_afd_gerado(
    afd: AFDCanonico, referencia: AFDCanonico | None = None
) -> dict[str, bool]:
    """Valida e interrompe se qualquer verificacao falhar."""
    resultados = diagnosticar_afd_gerado(afd, referencia)
    falhas = [chave for chave, ok in resultados.items() if not ok]
    if falhas:
        raise ValueError(f"AFD gerado reprovado nas verificacoes: {falhas}")
    return resultados


def diagnosticar_transformacao_gerada(
    antes: AFDCanonico,
    depois: AFDCanonico,
    codigo: str,
) -> dict[str, Any]:
    """Executa verificador especifico da Fase 1 e equivalencia quando aplicavel."""
    if codigo not in _VERIFICADORES:
        raise ValueError(f"Transformacao desconhecida: {codigo}")
    verificacao = _VERIFICADORES[codigo](antes, depois)
    resultados: dict[str, Any] = {
        "pre_condicoes": verificacao.valida,
        "mensagens": verificacao.mensagens,
    }
    if codigo != "T4":
        equivalente, contraexemplo = afds_equivalentes(antes, depois)
        resultados["equivalencia"] = equivalente
        resultados["contraexemplo"] = contraexemplo
    return resultados


def validar_transformacao_gerada(
    antes: AFDCanonico,
    depois: AFDCanonico,
    codigo: str,
) -> dict[str, Any]:
    """Valida transformacao e interrompe se houver falha."""
    resultados = diagnosticar_transformacao_gerada(antes, depois, codigo)
    if not resultados["pre_condicoes"]:
        raise ValueError(f"Transformacao {codigo} reprovou: {resultados['mensagens']}")
    if "equivalencia" in resultados and not resultados["equivalencia"]:
        raise ValueError(
            f"Transformacao {codigo} alterou a linguagem; contraexemplo: "
            f"{resultados['contraexemplo']!r}"
        )
    return resultados
