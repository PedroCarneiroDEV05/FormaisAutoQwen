"""Construtores determinísticos das familias liberadas da V4."""

from __future__ import annotations

from typing import Any, Callable

from src.verificadores_v4 import AFDCanonico

from .families import obter_familia
from .integration import validar_afd_gerado
from .metadata import Proveniencia
from .params import (
    VERSAO_GERADOR,
    ParametrosSemanticos,
    garantir_parametros,
)

Construtor = Callable[[ParametrosSemanticos], dict[str, Any]]


def _documento(
    *,
    spec_id: str,
    Q: tuple[str, ...],
    Sigma: tuple[str, ...],
    q0: str,
    F: tuple[str, ...],
    delta: dict[tuple[str, str], str],
    parametros: ParametrosSemanticos,
    kind: str = "afd_valid",
    convention: str = "total",
) -> dict[str, Any]:
    estados = tuple(sorted(set(Q)))
    simbolos = tuple(sorted(set(Sigma)))
    finais = tuple(sorted(set(F)))
    transicoes = [
        {"from": origem, "symbol": simbolo, "to": delta[(origem, simbolo)]}
        for origem, simbolo in sorted(delta)
    ]
    return {
        "schema_version": "afd-v4-1",
        "spec_id": spec_id,
        "kind": kind,
        "convention": convention,
        "claimed_language": {
            "family_id": parametros.family_id,
            "params": parametros.canonicos()["values"],
        },
        "Q": list(estados),
        "Sigma": list(simbolos),
        "Q0": [q0],
        "F": list(finais),
        "delta": transicoes,
        "epsilon_transitions": [],
        "claimed_transition_count": len(transicoes),
    }


def _f01(parametros: ParametrosSemanticos) -> dict[str, Any]:
    variante = parametros.values["variant"]
    simbolos = tuple(sorted(parametros.alphabet))
    if variante == "empty":
        Q, F, delta = ("q0",), (), {(("q0", a)): "q0" for a in simbolos}
    elif variante == "sigma_star":
        Q, F, delta = ("q0",), ("q0",), {(("q0", a)): "q0" for a in simbolos}
    elif variante == "epsilon":
        Q, F = ("q0", "q_sink"), ("q0",)
        delta = {(("q0", a)): "q_sink" for a in simbolos}
        delta.update({(("q_sink", a)): "q_sink" for a in simbolos})
    else:  # sigma_plus
        Q, F = ("q0", "q1"), ("q1",)
        delta = {(("q0", a)): "q1" for a in simbolos}
        delta.update({(("q1", a)): "q1" for a in simbolos})
    return _documento(
        spec_id=parametros.instance_id, Q=Q, Sigma=simbolos, q0="q0", F=F,
        delta=delta, parametros=parametros,
    )


def _f02(parametros: ParametrosSemanticos) -> dict[str, Any]:
    m = parametros.values["m"]
    k = parametros.values["k"]
    simbolos = tuple(sorted(parametros.alphabet))
    estados = tuple(f"q{i}" for i in range(m))
    delta = {
        (f"q{i}", a): f"q{(i + 1) % m}"
        for i in range(m)
        for a in simbolos
    }
    return _documento(
        spec_id=parametros.instance_id, Q=estados, Sigma=simbolos, q0="q0",
        F=(f"q{k}",), delta=delta, parametros=parametros,
    )


def _f04(parametros: ParametrosSemanticos) -> dict[str, Any]:
    m = parametros.values["m"]
    k = parametros.values["k"]
    alvo = parametros.values["symbol"]
    simbolos = tuple(sorted(parametros.alphabet))
    estados = tuple(f"q{i}" for i in range(m))
    delta: dict[tuple[str, str], str] = {}
    for i in range(m):
        for a in simbolos:
            delta[(f"q{i}", a)] = f"q{(i + 1) % m}" if a == alvo else f"q{i}"
    return _documento(
        spec_id=parametros.instance_id, Q=estados, Sigma=simbolos, q0="q0",
        F=(f"q{k}",), delta=delta, parametros=parametros,
    )


def _f05(parametros: ParametrosSemanticos) -> dict[str, Any]:
    n = parametros.values["n"]
    operador = parametros.values["operator"]
    alvo = parametros.values["symbol"]
    simbolos = tuple(sorted(parametros.alphabet))
    estados = tuple(f"q{i}" for i in range(n + 1)) + ("q_over",)
    delta: dict[tuple[str, str], str] = {}
    for i in range(n):
        for a in simbolos:
            delta[(f"q{i}", a)] = f"q{i + 1}" if a == alvo else f"q{i}"
    for a in simbolos:
        delta[("q_over", a)] = "q_over"
        delta[(f"q{n}", a)] = "q_over" if a == alvo else f"q{n}"
    if operador == "eq":
        finais = (f"q{n}",)
    elif operador == "ge":
        finais = (f"q{n}", "q_over")
    else:
        finais = tuple(f"q{i}" for i in range(n + 1))
    return _documento(
        spec_id=parametros.instance_id, Q=estados, Sigma=simbolos, q0="q0",
        F=finais, delta=delta, parametros=parametros,
    )


def _estados_prefixo(u: str) -> tuple[tuple[str, ...], dict[str, str]]:
    prefixos = ("",) + tuple(u[:i] for i in range(1, len(u) + 1))
    nomes = tuple(f"q{i}" for i in range(len(prefixos)))
    return nomes, dict(zip(prefixos, nomes))


def _proximo_prefixo(prefixo: str, simbolo: str, u: str) -> str:
    """Maior sufixo de prefixo+simbolo que e prefixo de u."""
    candidato = prefixo + simbolo
    for tamanho in range(min(len(candidato), len(u)), -1, -1):
        sufixo = candidato[-tamanho:] if tamanho else ""
        if u.startswith(sufixo):
            return sufixo
    return ""


def _f06(parametros: ParametrosSemanticos) -> dict[str, Any]:
    u = parametros.values["u"]
    simbolos = tuple(sorted(parametros.alphabet))
    nomes, mapa = _estados_prefixo(u)
    sumidouro = "q_sink"
    delta: dict[tuple[str, str], str] = {}
    for i, prefixo in enumerate(mapa):
        estado = nomes[i]
        if prefixo == u:
            for a in simbolos:
                delta[(estado, a)] = estado
            continue
        for a in simbolos:
            destino = nomes[i + 1] if a == u[len(prefixo)] else sumidouro
            delta[(estado, a)] = destino
    for a in simbolos:
        delta[(sumidouro, a)] = sumidouro
    return _documento(
        spec_id=parametros.instance_id, Q=nomes + (sumidouro,), Sigma=simbolos,
        q0=nomes[0], F=(nomes[-1],), delta=delta, parametros=parametros,
    )


def _kmp_delta(u: str, simbolos: tuple[str, ...], *, absorvente: str | None) -> tuple[tuple[str, ...], dict[str, str], dict[tuple[str, str], str]]:
    nomes, mapa = _estados_prefixo(u)
    delta: dict[tuple[str, str], str] = {}
    for i, prefixo in enumerate(mapa):
        estado = nomes[i]
        if absorvente is not None and prefixo == absorvente:
            for a in simbolos:
                delta[(estado, a)] = estado
            continue
        for a in simbolos:
            proximo = _proximo_prefixo(prefixo, a, u)
            delta[(estado, a)] = mapa[proximo]
    return nomes, mapa, delta


def _f07(parametros: ParametrosSemanticos) -> dict[str, Any]:
    u = parametros.values["u"]
    simbolos = tuple(sorted(parametros.alphabet))
    nomes, mapa, delta = _kmp_delta(u, simbolos, absorvente=None)
    return _documento(
        spec_id=parametros.instance_id, Q=nomes, Sigma=simbolos,
        q0=nomes[0], F=(mapa[u],), delta=delta, parametros=parametros,
    )


def _f08(parametros: ParametrosSemanticos) -> dict[str, Any]:
    u = parametros.values["u"]
    simbolos = tuple(sorted(parametros.alphabet))
    nomes, mapa, delta = _kmp_delta(u, simbolos, absorvente=u)
    return _documento(
        spec_id=parametros.instance_id, Q=nomes, Sigma=simbolos,
        q0=nomes[0], F=(mapa[u],), delta=delta, parametros=parametros,
    )


def _f09(parametros: ParametrosSemanticos) -> dict[str, Any]:
    u = parametros.values["u"]
    simbolos = tuple(sorted(parametros.alphabet))
    nomes, mapa, delta = _kmp_delta(u, simbolos, absorvente=u)
    finais = tuple(nome for nome in nomes if nome != mapa[u])
    return _documento(
        spec_id=parametros.instance_id, Q=nomes, Sigma=simbolos,
        q0=nomes[0], F=finais, delta=delta, parametros=parametros,
    )


_CONSTRUTORES: dict[str, Construtor] = {
    "F01": _f01, "F02": _f02, "F04": _f04, "F05": _f05,
    "F06": _f06, "F07": _f07, "F08": _f08, "F09": _f09,
}


def construir_com_proveniencia(
    parametros: ParametrosSemanticos,
) -> tuple[AFDCanonico, Proveniencia]:
    """Construtor publico com metadados completos e validacao da Fase 1."""
    garantir_parametros(parametros)
    documento = _CONSTRUTORES[parametros.family_id](parametros)
    afd = AFDCanonico.from_documento(documento)
    verificacoes = validar_afd_gerado(afd)
    familia = obter_familia(parametros.family_id)
    prov = Proveniencia(
        gerador=VERSAO_GERADOR,
        family_id=parametros.family_id,
        status_familia=familia.status,
        instance_id=parametros.instance_id,
        parametros=parametros.canonicos(),
        definicao_semantica=parametros.definicao_semantica,
        convencao=afd.convention,
        realization_id=f"{parametros.instance_id}::V0",
        verificacoes=verificacoes,
    )
    return afd, prov


def construir(parametros: ParametrosSemanticos) -> AFDCanonico:
    """Construtor publico: retorna apenas o AFD canonico."""
    afd, _ = construir_com_proveniencia(parametros)
    return afd


def _alcanca_final(norma: AFDCanonico, estado: str) -> bool:
    visitados = {estado}
    fila = [estado]
    while fila:
        atual = fila.pop(0)
        if atual in norma.F:
            return True
        for simbolo in norma.Sigma:
            destino = norma.delta.get((atual, simbolo))
            if destino is not None and destino not in visitados:
                visitados.add(destino)
                fila.append(destino)
    return False


def pares_removiveis(afd: AFDCanonico) -> list[tuple[str, str]]:
    """Pares cuja remocao preserva a linguagem sob sumidouro implicito."""
    norma = afd.normalizar()
    return sorted(
        (origem, simbolo)
        for (origem, simbolo), destino in afd.delta.items()
        if not _alcanca_final(norma, destino)
    )


def construir_parcial(
    afd: AFDCanonico,
    pares: list[tuple[str, str]] | None = None,
) -> AFDCanonico:
    """Remove pares seguros e retorna AFD parcial equivalente ao original."""
    alvo = pares if pares is not None else pares_removiveis(afd)
    if not alvo:
        raise ValueError("Nao ha pares removiveis sem alterar a linguagem")
    ausentes = set(alvo)
    if not ausentes <= set(afd.delta):
        raise ValueError("Um ou mais pares informados nao existem no AFD")
    nova_delta = {
        chave: destino for chave, destino in afd.delta.items() if chave not in ausentes
    }
    documento = dict(afd.documento_original)
    documento["kind"] = "afd_partial"
    documento["convention"] = "partial_implicit_sink"
    documento["delta"] = [
        {"from": o, "symbol": s, "to": nova_delta[(o, s)]}
        for o, s in sorted(nova_delta)
    ]
    documento["claimed_transition_count"] = len(nova_delta)
    parcial = AFDCanonico.from_documento(documento)
    validar_afd_gerado(parcial, referencia=afd)
    return parcial


def construir_lista_testes_basicos() -> list[ParametrosSemanticos]:
    """Casos obrigatorios do planejamento, sem materializar datasets."""
    casos = [
        ParametrosSemanticos("F01", ("a", "b"), {"variant": "empty"}),
        ParametrosSemanticos("F01", ("a", "b"), {"variant": "sigma_star"}),
        ParametrosSemanticos("F01", ("a", "b"), {"variant": "epsilon"}),
        ParametrosSemanticos("F01", ("a", "b"), {"variant": "sigma_plus"}),
        ParametrosSemanticos("F01", ("a",), {"variant": "sigma_plus"}),
        ParametrosSemanticos("F02", ("a", "b"), {"m": 2, "k": 0}),
        ParametrosSemanticos("F02", ("0", "1"), {"m": 3, "k": 2}),
        ParametrosSemanticos("F04", ("0", "1"), {"m": 2, "k": 0, "symbol": "0"}),
        ParametrosSemanticos("F05", ("0", "1"), {"n": 2, "operator": "eq", "symbol": "0"}),
        ParametrosSemanticos("F05", ("a", "b"), {"n": 1, "operator": "ge", "symbol": "a"}),
        ParametrosSemanticos("F05", ("0", "1"), {"n": 2, "operator": "le", "symbol": "0"}),
        ParametrosSemanticos("F06", ("a", "b"), {"u": "ab"}),
        ParametrosSemanticos("F06", ("a",), {"u": "a"}),
        ParametrosSemanticos("F07", ("0", "1"), {"u": "1"}),
        ParametrosSemanticos("F07", ("a", "b"), {"u": "ab"}),
        ParametrosSemanticos("F08", ("0", "1"), {"u": "01"}),
        ParametrosSemanticos("F08", ("a", "b"), {"u": "aba"}),
        ParametrosSemanticos("F09", ("0", "1"), {"u": "11"}),
        ParametrosSemanticos("F09", ("a", "b"), {"u": "ab"}),
    ]
    for caso in casos:
        garantir_parametros(caso)
    return casos
