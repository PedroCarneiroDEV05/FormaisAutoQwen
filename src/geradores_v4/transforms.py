"""Geracao controlada das transformacoes estruturais T1-T4 da V4."""

from __future__ import annotations

from typing import Any

from src.verificadores_v4 import AFDCanonico

from .builders import construir_parcial
from .integration import validar_transformacao_gerada
from .metadata import Proveniencia
from .params import VERSAO_GERADOR

DESCRICOES = {
    "T1": "Adicao de estado inalcançavel, sem completação de pares ausentes.",
    "T2a": "Completação com sumidouro alcançavel a partir de par ausente alcancavel.",
    "T2b": "Completação de pares ausentes originados exclusivamente em estados inalcançaveis.",
    "T3": "Duplicação de estado equivalente com redirecionamento controlado de uma transição.",
    "T4": "Renomeação de estados e símbolos por bijeção preservando a estrutura.",
}


def descrever_transformacao(codigo: str) -> str:
    if codigo not in DESCRICOES:
        raise ValueError(f"Transformacao desconhecida: {codigo}")
    return DESCRICOES[codigo]


def _novo_nome(estados: tuple[str, ...], base: str) -> str:
    existentes = set(estados)
    if base not in existentes:
        return base
    indice = 1
    while f"{base}_{indice}" in existentes:
        indice += 1
    return f"{base}_{indice}"


def _documento_de(
    afd: AFDCanonico,
    Q: tuple[str, ...],
    q0: str,
    F: tuple[str, ...],
    delta: dict[tuple[str, str], str],
    spec_id: str,
) -> dict[str, Any]:
    documento = dict(afd.documento_original)
    documento.update(
        {
            "spec_id": spec_id,
            "kind": "afd_partial" if afd.convention == "partial_implicit_sink" else "afd_valid",
            "convention": afd.convention,
            "Q": sorted(set(Q)),
            "Q0": [q0],
            "F": sorted(set(F)),
            "delta": [
                {"from": o, "symbol": s, "to": delta[(o, s)]}
                for o, s in sorted(delta)
            ],
            "epsilon_transitions": [],
            "claimed_transition_count": len(delta),
        }
    )
    return documento


def _proveniencia(
    antes: AFDCanonico,
    depois: AFDCanonico,
    codigo: str,
    detalhes: dict[str, Any],
    verificacoes: dict[str, Any],
) -> Proveniencia:
    original = antes.documento_original
    # claimed_language e opcional e anulavel no schema.Ausencia e null sao
    # tratados como "sem linguagem declarada", sem inventar uma declaracao.
    declarada = original.get("claimed_language")
    if declarada is None:
        declarada = {}
    return Proveniencia(
        gerador=VERSAO_GERADOR,
        family_id=declarada.get("family_id") or original["spec_id"],
        status_familia="derivada",
        instance_id=antes.spec_id,
        parametros=declarada.get("params", {}),
        definicao_semantica=f"{codigo} aplicada a {antes.spec_id}",
        convencao=depois.convention,
        realization_id=f"{depois.spec_id}::{codigo}",
        transformacao=codigo,
        detalhes_transformacao=detalhes,
        verificacoes={chave: bool(valor) for chave, valor in verificacoes.items() if isinstance(valor, bool)},
    )


def _gerar_t1(antes: AFDCanonico) -> tuple[AFDCanonico, dict[str, Any]]:
    nome = _novo_nome(antes.Q, "q_extra")
    delta = dict(antes.delta)
    for simbolo in antes.Sigma:
        delta[(nome, simbolo)] = nome
    documento = _documento_de(
        antes, antes.Q + (nome,), antes.q0, antes.F, delta,
        f"{antes.spec_id}_T1",
    )
    return AFDCanonico.from_documento(documento), {"estado_adicionado": nome}


def _gerar_t2(antes: AFDCanonico, codigo: str) -> tuple[AFDCanonico, dict[str, Any]]:
    if antes.convention != "partial_implicit_sink":
        raise ValueError(f"{codigo} exige AFD parcial")
    norma = antes.normalizar()
    documento = _documento_de(
        antes,
        norma.Q,
        norma.q0,
        norma.F,
        norma.delta,
        f"{antes.spec_id}_{codigo}",
    )
    documento["kind"] = "afd_valid"
    documento["convention"] = "total"
    return AFDCanonico.from_documento(documento), {"sumidouro": norma.sumidouro}


def _gerar_t3(
    antes: AFDCanonico,
    estado: str | None = None,
    simbolo: str | None = None,
) -> tuple[AFDCanonico, dict[str, Any]]:
    """Duplica estado equivalente redirecionando entrada externa.

    Regra deterministica de selecao: construir o conjunto de transicoes externas
    elegiveis ``(origem, simbolo) -> destino``, com origem alcancavel e origem
    diferente de destino; aplicar os filtros ``estado`` e ``simbolo`` quando
    informados; ordenar os candidatos restantes pela tupla
    ``(origem, simbolo, destino)`` em ordem lexicografica; escolher o primeiro.

    A restricao ``origem != destino`` e obrigatoria: redirecionar uma transicao
    propria do estado duplicado altera o comportamento da copia e pode mudar a
    linguagem (por exemplo, ao duplicar q0 em F02 com m=2 e k=0).
    """
    alcance = antes.alcance_original()
    externas = [
        (origem, simbolo_atual, destino)
        for (origem, simbolo_atual), destino in antes.delta.items()
        if origem in alcance and origem != destino
    ]

    if estado is not None and estado not in antes.Q:
        raise ValueError(f"T3: estado '{estado}' nao pertence a Q")

    # Filtros aplicados antes da escolha do alvo: simbolo isolado nao pode ser
    # descartado por causa de uma primeira entrada externa que leva a outro alvo.
    candidatos = sorted(
        (origem, simbolo_atual, destino)
        for origem, simbolo_atual, destino in externas
        if (estado is None or destino == estado)
        and (simbolo is None or simbolo_atual == simbolo)
    )
    if not candidatos:
        filtros: list[str] = []
        if estado is not None:
            filtros.append(f"estado='{estado}'")
        if simbolo is not None:
            filtros.append(f"simbolo='{simbolo}'")
        sufixo = f" com filtros {', '.join(filtros)}" if filtros else ""
        raise ValueError(
            "T3 rejeitada: nenhuma transicao entrante externa elegivel"
            f"{sufixo} (origem alcancavel e origem diferente do destino)"
        )
    origem, simbolo_escolhido, alvo = candidatos[0]

    copia = _novo_nome(antes.Q, f"{alvo}_copia")
    delta = dict(antes.delta)
    for (origem_atual, simbolo_atual), destino_original in antes.delta.items():
        if origem_atual == alvo:
            delta[(copia, simbolo_atual)] = (
                copia if destino_original == alvo else destino_original
            )
    delta[(origem, simbolo_escolhido)] = copia

    finais = set(antes.F)
    if alvo in finais:
        finais.add(copia)
    documento = _documento_de(
        antes, antes.Q + (copia,), antes.q0, tuple(finais), delta,
        f"{antes.spec_id}_T3",
    )
    detalhes = {
        "estado_duplicado": alvo,
        "copia": copia,
        "transicao_redirecionada": {
            "from": origem,
            "symbol": simbolo_escolhido,
            "to": copia,
        },
        "regra_selecao": "menor tupla (origem, simbolo, destino) externa e alcancavel apos filtros",
        "origem_diferente_do_alvo": origem != alvo,
    }
    return AFDCanonico.from_documento(documento), detalhes


def _gerar_t4(
    antes: AFDCanonico,
    mapa_estados: dict[str, str] | None = None,
    mapa_simbolos: dict[str, str] | None = None,
) -> tuple[AFDCanonico, dict[str, Any]]:
    estados_ordenados = [antes.q0] + sorted(estado for estado in antes.Q if estado != antes.q0)
    simbolos_ordenados = tuple(sorted(antes.Sigma))
    mapa_e = mapa_estados or {estado: f"s{i}" for i, estado in enumerate(estados_ordenados)}
    mapa_s = mapa_simbolos or {simbolo: f"x{i}" for i, simbolo in enumerate(simbolos_ordenados)}
    if set(mapa_e) != set(antes.Q) or set(mapa_s) != set(antes.Sigma):
        raise ValueError("Bijecoes T4 devem cobrir exatamente estados e simbolos originais")

    delta = {
        (mapa_e[origem], mapa_s[simbolo]): mapa_e[destino]
        for (origem, simbolo), destino in antes.delta.items()
    }
    documento = dict(antes.documento_original)
    documento.update(
        {
            "spec_id": f"{antes.spec_id}_T4",
            "Q": sorted(mapa_e.values()),
            "Sigma": sorted(mapa_s.values()),
            "Q0": [mapa_e[antes.q0]],
            "F": sorted(mapa_e[estado] for estado in antes.F),
            "delta": [
                {"from": o, "symbol": s, "to": delta[(o, s)]}
                for o, s in sorted(delta)
            ],
            "epsilon_transitions": [],
            "claimed_transition_count": len(delta),
        }
    )
    return AFDCanonico.from_documento(documento), {
        "mapa_estados": mapa_e,
        "mapa_simbolos": mapa_s,
    }


def aplicar_transformacao(
    afd: AFDCanonico,
    codigo: str,
    **opcoes: Any,
) -> tuple[AFDCanonico, Proveniencia]:
    """Aplica transformacao, valida com a Fase 1 e retorna AFD + proveniencia."""
    if codigo == "T1":
        depois, detalhes = _gerar_t1(afd)
    elif codigo == "T2a":
        depois, detalhes = _gerar_t2(afd, codigo)
    elif codigo == "T2b":
        depois, detalhes = _gerar_t2(afd, codigo)
    elif codigo == "T3":
        depois, detalhes = _gerar_t3(
            afd, opcoes.get("estado"), opcoes.get("simbolo")
        )
    elif codigo == "T4":
        depois, detalhes = _gerar_t4(
            afd, opcoes.get("mapa_estados"), opcoes.get("mapa_simbolos")
        )
    else:
        raise ValueError(f"Transformacao desconhecida: {codigo}")

    verificacoes = validar_transformacao_gerada(afd, depois, codigo)
    prov = _proveniencia(afd, depois, codigo, detalhes, verificacoes)
    return depois, prov


def criar_caso_t2b(afd: AFDCanonico) -> AFDCanonico:
    """Prepara AFD parcial com ausencias apenas em estado inalcançavel."""
    com_extra, _ = aplicar_transformacao(afd, "T1")
    estado_extra = None
    for nome in com_extra.Q:
        if nome.startswith("q_extra"):
            estado_extra = nome
            break
    if estado_extra is None:
        raise RuntimeError("T1 nao produziu estado inalcançavel")
    pares = [(estado_extra, simbolo) for simbolo in sorted(com_extra.Sigma)]
    return construir_parcial(com_extra, pares)
