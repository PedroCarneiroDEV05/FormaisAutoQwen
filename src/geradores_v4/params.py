"""Parametros semanticos e identificadores estaveis das instancias V4."""

from __future__ import annotations

import hashlib
import json
from dataclasses import dataclass
from typing import Any, Mapping

from .families import obter_familia

VERSAO_GERADOR = "gerador-v4-2"


@dataclass(frozen=True)
class ParametrosSemanticos:
    """Parametros completos e validaveis de uma instancia semantica."""

    family_id: str
    alphabet: tuple[str, ...]
    values: Mapping[str, Any]

    def canonicos(self) -> dict[str, Any]:
        """Representacao deterministica, independente de ordem de iteracao."""
        return {
            "family_id": self.family_id,
            "alphabet": sorted(self.alphabet),
            "values": json.loads(
                json.dumps(self.values, sort_keys=True, ensure_ascii=False)
            ),
        }

    def serializar(self) -> str:
        return json.dumps(
            self.canonicos(),
            sort_keys=True,
            ensure_ascii=False,
            separators=(",", ":"),
        )

    @property
    def instance_id(self) -> str:
        """SHA-256 estavel entre processos; nao usa hash() do Python."""
        digest = hashlib.sha256(self.serializar().encode("utf-8")).hexdigest()
        return f"{self.family_id}_{digest[:16]}"

    @property
    def definicao_semantica(self) -> str:
        partes = [f"{chave}={valor!r}" for chave, valor in sorted(self.values.items())]
        return f"{self.family_id}(Σ={{{','.join(sorted(self.alphabet))}}}, " + ", ".join(partes) + ")"


def _alfabeto_valido(alfabeto: tuple[str, ...]) -> bool:
    return (
        bool(alfabeto)
        and len(set(alfabeto)) == len(alfabeto)
        and all(isinstance(simbolo, str) and len(simbolo) == 1 for simbolo in alfabeto)
    )


def validar_parametros(parametros: ParametrosSemanticos) -> list[str]:
    """Valida parametros contra o catalogo canonico. Nao constroi AFD."""
    erros: list[str] = []
    try:
        familia = obter_familia(parametros.family_id)
    except KeyError as exc:
        return [str(exc)]

    if familia.status != "liberada":
        return [f"Familia {familia.codigo} e reservada e nao pode ser construida nesta fase"]

    if not _alfabeto_valido(parametros.alphabet):
        erros.append("alfabeto deve ser nao vazio, unico e de simbolos unitarios")

    # O alfabeto e um campo proprio de ParametrosSemanticos; no catalogo ele
    # aparece apenas como documentacao da assinatura.
    permitidos = set(familia.parametros) - {"alphabet"}
    fornecidos = set(parametros.values)
    if fornecidos != permitidos:
        erros.append(
            f"parametros esperados {sorted(permitidos)}, obtidos {sorted(fornecidos)}"
        )
        return erros

    valores = parametros.values
    alfabeto = set(parametros.alphabet)

    if parametros.family_id == "F01":
        if valores["variant"] not in {"empty", "sigma_star", "epsilon", "sigma_plus"}:
            erros.append("variant invalido para F01")

    elif parametros.family_id == "F02":
        if valores["m"] not in (2, 3):
            erros.append("m deve ser 2 ou 3")
        if not isinstance(valores["k"], int) or not 0 <= valores["k"] < valores["m"]:
            erros.append("k fora do intervalo 0..m-1")

    elif parametros.family_id == "F04":
        if valores["m"] not in (2, 3):
            erros.append("m deve ser 2 ou 3")
        if not isinstance(valores["k"], int) or not 0 <= valores["k"] < valores["m"]:
            erros.append("k fora do intervalo 0..m-1")
        if len(parametros.alphabet) < 2:
            erros.append("F04 exige |Σ| >= 2")
        if valores["symbol"] not in alfabeto:
            erros.append("symbol fora de Σ")

    elif parametros.family_id == "F05":
        if not isinstance(valores["n"], int) or not 1 <= valores["n"] <= 3:
            erros.append("n deve estar em 1..3")
        if valores["operator"] not in {"eq", "ge", "le"}:
            erros.append("operador invalido para F05")
        if len(parametros.alphabet) < 2:
            erros.append("F05 exige |Σ| >= 2")
        if valores["symbol"] not in alfabeto:
            erros.append("symbol fora de Σ")

    elif parametros.family_id in {"F06", "F07"}:
        u = valores["u"]
        if not isinstance(u, str) or not 1 <= len(u) <= 3:
            erros.append("u deve ter comprimento 1..3")
        elif any(simbolo not in alfabeto for simbolo in u):
            erros.append("simbolos de u fora de Σ")

    elif parametros.family_id in {"F08", "F09"}:
        u = valores["u"]
        if not isinstance(u, str) or not 2 <= len(u) <= 3:
            erros.append("u deve ter comprimento 2 ou 3")
        elif any(simbolo not in alfabeto for simbolo in u):
            erros.append("simbolos de u fora de Σ")

    return erros


def garantir_parametros(parametros: ParametrosSemanticos) -> None:
    erros = validar_parametros(parametros)
    if erros:
        raise ValueError("; ".join(erros))
