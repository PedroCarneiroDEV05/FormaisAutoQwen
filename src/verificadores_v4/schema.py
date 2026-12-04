"""Validacao do envelope JSON afd-v4-1.

O arquivo ``configs/afd-v4-1.schema.json`` declara o padrao JSON Schema Draft
2020-12. Este modulo implementa **apenas o subconjunto de keywords efetivamente
necessario ao schema atual**, sem dependencias externas; nao e um validador
generico e completo do padrao. As keywords implementadas sao: ``$ref``, ``type``,
``const``, ``enum``, ``required``, ``properties``, ``additionalProperties``,
``items``, ``minItems``, ``maxItems``, ``uniqueItems``, ``minLength``, ``minimum``,
``oneOf``, ``allOf``, ``if`` e ``then``. Anotacoes como ``$schema``, ``$id``,
``title`` e ``description`` sao ignoradas, e ``$defs`` e resolvido sob demanda
por ``$ref``.

A validacao de relacionamentos entre campos (F subset de Q, referencias de
transicao, determinismo, completude) fica em ``validar_documento`` e nao e
confundida com validade matematica do AFD, que cabe ao verificador formal.
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

CAMINHO_SCHEMA = (
    Path(__file__).resolve().parents[2] / "configs" / "afd-v4-1.schema.json"
)


def carregar_schema(caminho: Path | None = None) -> dict[str, Any]:
    """Carrega o JSON Schema Draft 2020-12 do envelope afd-v4-1."""
    alvo = caminho or CAMINHO_SCHEMA
    with alvo.open("r", encoding="utf-8") as arquivo:
        return json.load(arquivo)


def _resolver_ref(raiz: dict[str, Any], ref: str) -> dict[str, Any]:
    if not ref.startswith("#/"):
        raise ValueError(f"Referencia nao local nao suportada: {ref}")
    atual: Any = raiz
    for parte in ref[2:].split("/"):
        parte = parte.replace("~1", "/").replace("~0", "~")
        if not isinstance(atual, dict) or parte not in atual:
            raise ValueError(f"Referencia inexistente no schema: {ref}")
        atual = atual[parte]
    if not isinstance(atual, dict):
        raise ValueError(f"Referencia nao e um objeto: {ref}")
    return atual


def _eh_numero(instancia: Any) -> bool:
    """Numeros JSON: int/float, excluindo booleanos."""
    return isinstance(instancia, (int, float)) and not isinstance(instancia, bool)


def _tipo_correspondente(instancia: Any, tipo: str) -> bool:
    if tipo == "object":
        return isinstance(instancia, dict)
    if tipo == "array":
        return isinstance(instancia, list)
    if tipo == "string":
        return isinstance(instancia, str)
    if tipo == "integer":
        # Draft 2020-12: numeros com parte fracionaria zero, inclusive 4.0 e -2.0.
        return _eh_numero(instancia) and float(instancia).is_integer()
    if tipo == "number":
        return _eh_numero(instancia)
    if tipo == "boolean":
        return isinstance(instancia, bool)
    if tipo == "null":
        return instancia is None
    return True


def _validar(
    instancia: Any,
    schema: dict[str, Any],
    raiz: dict[str, Any],
    caminho: str,
    erros: list[str],
) -> None:
    if "$ref" in schema:
        _validar(instancia, _resolver_ref(raiz, schema["$ref"]), raiz, caminho, erros)
        return

    if "type" in schema:
        tipos = schema["type"]
        tipos = [tipos] if isinstance(tipos, str) else tipos
        if not any(_tipo_correspondente(instancia, t) for t in tipos):
            erros.append(f"{caminho}: tipo esperado {tipos}, obtido {type(instancia).__name__}")
            return

    if "const" in schema and instancia != schema["const"]:
        erros.append(f"{caminho}: valor deve ser {schema['const']!r}")

    if "enum" in schema and instancia not in schema["enum"]:
        erros.append(f"{caminho}: valor {instancia!r} nao pertence a {schema['enum']!r}")

    if "minimum" in schema and _eh_numero(instancia):
        if instancia < schema["minimum"]:
            erros.append(
                f"{caminho}: valor {instancia!r} abaixo do minimo {schema['minimum']!r}"
            )

    if isinstance(instancia, dict):
        for chave in schema.get("required", []):
            if chave not in instancia:
                erros.append(f"{caminho}: campo obrigatorio ausente '{chave}'")

        propriedades = schema.get("properties", {})
        for chave, sub_schema in propriedades.items():
            if chave in instancia:
                _validar(instancia[chave], sub_schema, raiz, f"{caminho}.{chave}", erros)

        if schema.get("additionalProperties") is False:
            extras = sorted(set(instancia) - set(propriedades))
            for chave in extras:
                erros.append(f"{caminho}: propriedade adicional nao permitida '{chave}'")

    if isinstance(instancia, list):
        if "minItems" in schema and len(instancia) < schema["minItems"]:
            erros.append(f"{caminho}: menos de {schema['minItems']} itens")
        if "maxItems" in schema and len(instancia) > schema["maxItems"]:
            erros.append(f"{caminho}: mais de {schema['maxItems']} itens")
        if schema.get("uniqueItems"):
            vistos: set[str] = set()
            for indice, item in enumerate(instancia):
                chave = json.dumps(item, sort_keys=True, ensure_ascii=False)
                if chave in vistos:
                    erros.append(f"{caminho}[{indice}]: item duplicado")
                vistos.add(chave)
        if "items" in schema:
            for indice, item in enumerate(instancia):
                _validar(item, schema["items"], raiz, f"{caminho}[{indice}]", erros)

    if isinstance(instancia, str) and "minLength" in schema:
        if len(instancia) < schema["minLength"]:
            erros.append(f"{caminho}: string mais curta que {schema['minLength']}")

    if "oneOf" in schema:
        ok = 0
        for indice, sub_schema in enumerate(schema["oneOf"]):
            locais: list[str] = []
            _validar(instancia, sub_schema, raiz, caminho, locais)
            if not locais:
                ok += 1
        if ok != 1:
            erros.append(f"{caminho}: oneOf exige exatamente uma alternativa valida (obtidas {ok})")

    if "allOf" in schema:
        for sub_schema in schema.get("allOf", []):
            _validar(instancia, sub_schema, raiz, caminho, erros)

    if "if" in schema:
        locais: list[str] = []
        _validar(instancia, schema["if"], raiz, caminho, locais)
        if not locais and "then" in schema:
            _validar(instancia, schema["then"], raiz, caminho, erros)


def validar_schema_json(
    instancia: Any, schema: dict[str, Any] | None = None
) -> list[str]:
    """Valida o documento contra o JSON Schema Draft 2020-12."""
    schema = schema or carregar_schema()
    erros: list[str] = []
    _validar(instancia, schema, schema, "$", erros)
    return erros


def validar_documento(
    documento: Any, schema: dict[str, Any] | None = None
) -> list[str]:
    """Valida envelope e consistencias basicas de representacao.

    Nao decide se o AFD e matematicamente valido: isso e feito por
    :func:`src.verificadores_v4.validator.validar_estrutura`.
    """
    erros = validar_schema_json(documento, schema)
    if not isinstance(documento, dict) or erros:
        return erros

    kind = documento.get("kind")
    if kind not in {"afd_valid", "afd_partial", "invalid_structure"}:
        return erros

    Q = documento.get("Q", [])
    Sigma = documento.get("Sigma", [])
    Q0 = documento.get("Q0", [])
    F = documento.get("F", [])
    delta = documento.get("delta", [])
    epsilon = documento.get("epsilon_transitions", [])
    convention = documento.get("convention")

    conjunto_q = set(Q)
    conjunto_sigma = set(Sigma)

    if kind in {"afd_valid", "afd_partial"}:
        convencao_esperada = "total" if kind == "afd_valid" else "partial_implicit_sink"
        if convention != convencao_esperada:
            erros.append(f"$.convention: esperado '{convencao_esperada}' para kind '{kind}'")
        if len(Q0) != 1:
            erros.append("$.Q0: AFD exige exatamente um estado inicial")
        elif Q0[0] not in conjunto_q:
            erros.append(f"$.Q0[0]: estado inicial '{Q0[0]}' fora de Q")
        for indice, estado in enumerate(F):
            if estado not in conjunto_q:
                erros.append(f"$.F[{indice}]: estado final '{estado}' fora de Q")
        if epsilon:
            erros.append("$.epsilon_transitions: transicoes epsilon proibidas em AFD")

        pares_vistos: set[tuple[str, str]] = set()
        for indice, transicao in enumerate(delta):
            origem = transicao["from"]
            simbolo = transicao["symbol"]
            destino = transicao["to"]
            if origem not in conjunto_q:
                erros.append(f"$.delta[{indice}].from: origem '{origem}' fora de Q")
            if destino not in conjunto_q:
                erros.append(f"$.delta[{indice}].to: destino '{destino}' fora de Q")
            if simbolo not in conjunto_sigma:
                erros.append(f"$.delta[{indice}].symbol: simbolo '{simbolo}' fora de Sigma")
            if simbolo == "ε":
                erros.append(f"$.delta[{indice}].symbol: epsilon nao pode ser simbolo de transicao")
            par = (origem, simbolo)
            if par in pares_vistos:
                erros.append(f"$.delta[{indice}]: transicao duplicada para {par}")
            pares_vistos.add(par)

        contagem = documento.get("claimed_transition_count")
        if contagem is not None and contagem != len(delta):
            erros.append(
                f"$.claimed_transition_count: declarado {contagem}, real {len(delta)}"
            )

        if kind == "afd_valid" and conjunto_q and conjunto_sigma:
            ausentes = [
                (estado, simbolo)
                for estado in Q
                for simbolo in Sigma
                if (estado, simbolo) not in pares_vistos
            ]
            for estado, simbolo in ausentes:
                erros.append(
                    f"$.delta: par ausente ({estado}, {simbolo}) sob convencao total"
                )

    return erros
