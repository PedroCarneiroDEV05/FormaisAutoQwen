"""Validador minimo e determinista do contrato de registros da Fase 3."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

RAIZ = Path(__file__).resolve().parents[3]
CAMINHO_SCHEMA = RAIZ / "configs" / "v4-fase3-dataset.schema.json"


def carregar_schema(caminho: Path | None = None) -> dict[str, Any]:
    alvo = caminho or CAMINHO_SCHEMA
    return json.loads(alvo.read_text(encoding="utf-8"))


def _tipo_ok(valor: Any, tipo: Any) -> bool:
    tipos = tipo if isinstance(tipo, list) else [tipo]
    for nome in tipos:
        if nome == "object" and isinstance(valor, dict):
            return True
        if nome == "array" and isinstance(valor, list):
            return True
        if nome == "string" and isinstance(valor, str):
            return True
        if nome == "null" and valor is None:
            return True
        if nome == "boolean" and isinstance(valor, bool):
            return True
        if nome == "integer" and isinstance(valor, int) and not isinstance(valor, bool):
            return True
    return False


def _validar(valor: Any, regra: dict[str, Any], caminho: str) -> list[str]:
    erros: list[str] = []
    if "enum" in regra and valor not in regra["enum"]:
        erros.append(f"{caminho}: valor fora do enum permitido")
    if "const" in regra and valor != regra["const"]:
        erros.append(f"{caminho}: valor diferente de const")
    if "type" in regra and not _tipo_ok(valor, regra["type"]):
        erros.append(f"{caminho}: tipo inesperado")
        return erros
    if isinstance(valor, str):
        minimo = regra.get("minLength", 0)
        if len(valor) < minimo:
            erros.append(f"{caminho}: texto muito curto")
    if isinstance(valor, list):
        if len(valor) < regra.get("minItems", 0):
            erros.append(f"{caminho}: lista muito curta")
        item = regra.get("items")
        if isinstance(item, dict):
            for indice, elemento in enumerate(valor):
                erros.extend(_validar(elemento, item, f"{caminho}[{indice}]"))
    if isinstance(valor, dict):
        for chave in regra.get("required", []):
            if chave not in valor:
                erros.append(f"{caminho}.{chave}: campo ausente")
        propriedades = regra.get("properties", {})
        for chave, subregra in propriedades.items():
            if chave in valor:
                erros.extend(_validar(valor[chave], subregra, f"{caminho}.{chave}"))
        if regra.get("additionalProperties") is False:
            for chave in valor:
                if chave not in propriedades:
                    erros.append(f"{caminho}.{chave}: campo nao permitido")
    return erros


def validar_registro(registro: dict[str, Any], schema: dict[str, Any] | None = None) -> list[str]:
    """Retorna a lista de violacoes do contrato de um registro."""
    return _validar(registro, schema or carregar_schema(), "$")


def validar_registros(registros: list[dict[str, Any]]) -> list[str]:
    schema = carregar_schema()
    erros: list[str] = []
    for indice, registro in enumerate(registros):
        erros.extend(f"registro {indice}: {item}" for item in validar_registro(registro, schema))
    return erros
