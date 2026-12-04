"""Validacao estrutural independente de documentos afd-v4-1."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Iterable

from .model import AFDCanonico


@dataclass(frozen=True)
class Diagnostico:
    codigo: str
    severidade: str  # "erro" | "aviso"
    caminho: str
    mensagem: str


@dataclass(frozen=True)
class Diagnosticos:
    itens: tuple[Diagnostico, ...] = ()

    @property
    def erros(self) -> tuple[Diagnostico, ...]:
        return tuple(item for item in self.itens if item.severidade == "erro")

    @property
    def avisos(self) -> tuple[Diagnostico, ...]:
        return tuple(item for item in self.itens if item.severidade == "aviso")

    @property
    def valido(self) -> bool:
        return not self.erros

    def __bool__(self) -> bool:
        return bool(self.itens)

    def __iter__(self) -> Iterable[Diagnostico]:
        return iter(self.itens)

    def codigos(self) -> tuple[str, ...]:
        return tuple(item.codigo for item in self.itens)


def _erro(codigo: str, caminho: str, mensagem: str) -> Diagnostico:
    return Diagnostico(codigo, "erro", caminho, mensagem)


def _aviso(codigo: str, caminho: str, mensagem: str) -> Diagnostico:
    return Diagnostico(codigo, "aviso", caminho, mensagem)


def validar_estrutura(dado: dict[str, Any] | AFDCanonico) -> Diagnosticos:
    """Verifica propriedades formais. Nao usa o gerador nem respostas do modelo."""
    documento = dado.documento_original if isinstance(dado, AFDCanonico) else dado
    if not isinstance(documento, dict):
        return Diagnosticos((_erro("DOCUMENTO_INVALIDO", "$", "Esperado objeto JSON"),))

    itens: list[Diagnostico] = []
    kind = documento.get("kind")
    convencao = documento.get("convention")
    Q = documento.get("Q") or []
    Sigma = documento.get("Sigma") or []
    Q0 = documento.get("Q0") or []
    F = documento.get("F") or []
    delta = documento.get("delta") or []
    epsilon = documento.get("epsilon_transitions") or []

    if kind not in {"afd_valid", "afd_partial", "invalid_structure"}:
        itens.append(_erro("KIND_INVALIDO", "$.kind", f"kind desconhecido: {kind!r}"))
    if convencao not in {"total", "partial_implicit_sink"}:
        itens.append(
            _erro("CONVENCAO_INVALIDA", "$.convention", f"convencao desconhecida: {convencao!r}")
        )
    if kind == "afd_valid" and convencao != "total":
        itens.append(
            _erro("CONVENCAO_INCOMPATIVEL", "$.convention", "afd_valid exige convention='total'")
        )
    if kind == "afd_partial" and convencao != "partial_implicit_sink":
        itens.append(
            _erro(
                "CONVENCAO_INCOMPATIVEL",
                "$.convention",
                "afd_partial exige convention='partial_implicit_sink'",
            )
        )

    conjunto_q = set(Q)
    conjunto_sigma = set(Sigma)

    if not Q:
        itens.append(_erro("ESTADOS_VAZIO", "$.Q", "Q nao pode ser vazio"))
    for indice, estado in enumerate(Q):
        if not isinstance(estado, str) or not estado:
            itens.append(
                _erro("ESTADO_NOME_VAZIO", f"$.Q[{indice}]", "Nome de estado vazio")
            )
    if len(Q) != len(conjunto_q):
        itens.append(_erro("ESTADOS_DUPLICADOS", "$.Q", "Q contem estados repetidos"))

    if kind in {"afd_valid", "afd_partial"} and not Sigma:
        itens.append(_erro("ALFABETO_VAZIO", "$.Sigma", "Sigma nao pode ser vazio"))
    for indice, simbolo in enumerate(Sigma):
        if simbolo == "ε":
            itens.append(
                _erro(
                    "SIMBOLO_EPSILON_NO_ALFABETO",
                    f"$.Sigma[{indice}]",
                    "epsilon nao pode pertencer a Sigma",
                )
            )
        elif len(simbolo) != 1:
            itens.append(
                _erro(
                    "SIMBOLO_MULTI_CARACTERE",
                    f"$.Sigma[{indice}]",
                    "Simbolo de Sigma deve ter um caractere",
                )
            )

    if kind in {"afd_valid", "afd_partial"}:
        if len(Q0) == 0:
            itens.append(_erro("ESTADO_INICIAL_AUSENTE", "$.Q0", "Q0 deve ter um estado"))
        elif len(Q0) > 1:
            itens.append(
                _erro(
                    "MULTIPLOS_ESTADOS_INICIAIS",
                    "$.Q0",
                    f"AFD exige estado inicial unico; encontrados {len(Q0)}",
                )
            )
        if not F:
            itens.append(
                _aviso(
                    "SEM_ESTADOS_FINAIS",
                    "$.F",
                    "F vazio e estruturalmente valido; linguagem reconhecida e vazia",
                )
            )

    for indice, inicial in enumerate(Q0):
        if inicial not in conjunto_q:
            itens.append(
                _erro(
                    "ESTADO_INICIAL_FORA_DE_Q",
                    f"$.Q0[{indice}]",
                    f"Estado inicial '{inicial}' fora de Q",
                )
            )
    for indice, final in enumerate(F):
        if final not in conjunto_q:
            itens.append(
                _erro(
                    "ESTADO_FINAL_FORA_DE_Q",
                    f"$.F[{indice}]",
                    f"Estado final '{final}' fora de Q",
                )
            )
    for indice, transicao in enumerate(epsilon):
        itens.append(
            _erro(
                "TRANSICAO_EPSILON",
                f"$.epsilon_transitions[{indice}]",
                "Transicao epsilon nao pertence a um AFD",
            )
        )

    pares_vistos: dict[tuple[str, str], list[str]] = {}
    for indice, transicao in enumerate(delta):
        origem = transicao.get("from")
        simbolo = transicao.get("symbol")
        destino = transicao.get("to")
        caminho = f"$.delta[{indice}]"
        if origem not in conjunto_q:
            itens.append(
                _erro("TRANSICAO_ORIGEM_INVALIDA", f"{caminho}.from", f"Origem '{origem}' fora de Q")
            )
        if destino not in conjunto_q:
            itens.append(
                _erro(
                    "TRANSICAO_DESTINO_INVALIDO",
                    f"{caminho}.to",
                    f"Destino '{destino}' fora de Q",
                )
            )
        if simbolo not in conjunto_sigma:
            itens.append(
                _erro(
                    "SIMBOLO_FORA_DO_ALFABETO",
                    f"{caminho}.symbol",
                    f"Simbolo '{simbolo}' fora de Sigma",
                )
            )
        par = (origem, simbolo)
        if par in pares_vistos:
            destinos = pares_vistos[par] + [destino]
            if len(set(destinos)) > 1:
                itens.append(
                    _erro(
                        "NAO_DETERMINISMO",
                        caminho,
                        f"Par {par} possui destinos {destinos}",
                    )
                )
            else:
                itens.append(
                    _aviso(
                        "TRANSICAO_REDUNDANTE",
                        caminho,
                        f"Par {par} repetido com o mesmo destino",
                    )
                )
        pares_vistos.setdefault(par, []).append(destino)

    if kind == "afd_valid" and convencao == "total" and conjunto_q and conjunto_sigma:
        ausentes = [
            (estado, simbolo)
            for estado in Q
            for simbolo in Sigma
            if (estado, simbolo) not in pares_vistos
        ]
        for estado, simbolo in ausentes:
            itens.append(
                _erro(
                    "TRANSICAO_AUSENTE",
                    "$.delta",
                    f"Par ({estado}, {simbolo}) sem destino sob convencao total",
                )
            )
    elif kind == "afd_partial" and conjunto_q and conjunto_sigma:
        ausentes = [
            (estado, simbolo)
            for estado in Q
            for simbolo in Sigma
            if (estado, simbolo) not in pares_vistos
        ]
        if ausentes:
            itens.append(
                _aviso(
                    "TRANSICOES_PARCIAIS_DECLARADAS",
                    "$.delta",
                    f"{len(ausentes)} pares ausentes sob convencao parcial",
                )
            )

    contagem = documento.get("claimed_transition_count")
    if kind in {"afd_valid", "afd_partial"} and contagem is not None:
        if contagem != len(delta):
            itens.append(
                _erro(
                    "CONTAGEM_DECLARADA_INCORRETA",
                    "$.claimed_transition_count",
                    f"Declarado {contagem}, real {len(delta)}",
                )
            )

    return Diagnosticos(tuple(itens))
