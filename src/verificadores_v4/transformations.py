"""Verificacao das pre-condicoes das transformacoes estruturais V4.

Nenhuma transformacao e gerada aqui. As funcoes apenas verificam que um par
(antes, depois) satisfaz T1, T2a, T2b, T3 ou T4 e que a linguagem foi preservada.
"""

from __future__ import annotations

from dataclasses import dataclass
from itertools import permutations

from .equivalence import afds_equivalentes, estados_equivalentes
from .model import AFDCanonico


@dataclass(frozen=True)
class VerificacaoTransformacao:
    identificador: str
    valida: bool
    mensagens: tuple[str, ...]


def _resultado(
    identificador: str, mensagens: list[str], valido: bool
) -> VerificacaoTransformacao:
    return VerificacaoTransformacao(identificador, valido, tuple(mensagens))


def _alcance(afd: AFDCanonico) -> set[str]:
    """Alcance na representacao original (sem completação)."""
    visitados = {afd.q0}
    fila = [afd.q0]
    while fila:
        atual = fila.pop(0)
        for simbolo in afd.Sigma:
            destino = afd.delta.get((atual, simbolo))
            if destino is not None and destino not in visitados:
                visitados.add(destino)
                fila.append(destino)
    return visitados


def _transicoes_originais(afd: AFDCanonico, Q: set[str], Sigma: tuple[str, ...]) -> dict:
    return {
        chave: destino
        for chave, destino in afd.delta.items()
        if chave[0] in Q and chave[1] in Sigma
    }


def _equivalente(
    antes: AFDCanonico, depois: AFDCanonico, politica_alfabetos: str = "exigir_iguais"
) -> bool:
    return afds_equivalentes(
        antes, depois, politica_alfabetos=politica_alfabetos
    )[0]


def verificar_t1(antes: AFDCanonico, depois: AFDCanonico) -> VerificacaoTransformacao:
    """Adicao de estado inalcançavel, sem completar transicoes ausentes."""
    mensagens: list[str] = []
    adicionados = set(depois.Q) - set(antes.Q)
    removidos = set(antes.Q) - set(depois.Q)
    if removidos:
        mensagens.append(f"T1 nao pode remover estados: {sorted(removidos)}")
    if len(adicionados) != 1:
        mensagens.append(f"T1 exige exatamente um estado adicionado; obtidos {sorted(adicionados)}")
    if adicionados and adicionados & _alcance(depois):
        mensagens.append("Estado adicionado e alcancavel; T1 exige estado inalcancavel")

    Q_antigo = set(antes.Q)
    Sigma = antes.Sigma
    transicoes = _transicoes_originais(depois, Q_antigo, Sigma)
    if transicoes != antes.delta:
        mensagens.append("T1 nao pode alterar transicoes dos estados originais")
    ausentes_depois = {
        par for par in depois.pares_ausentes() if par[0] in Q_antigo and par[1] in Sigma
    }
    if set(antes.pares_ausentes()) != ausentes_depois:
        mensagens.append("T1 nao pode completar transicoes ausentes")
    if not _equivalente(antes, depois):
        mensagens.append(" linguagem alterada apos T1")
    return _resultado("T1", mensagens, not mensagens)


def _verificar_completação(
    antes: AFDCanonico,
    depois: AFDCanonico,
    *,
    exigir_alcancavel: bool,
) -> list[str]:
    mensagens: list[str] = []
    if antes.convention != "partial_implicit_sink":
        mensagens.append("Completação exige AFD original sob convencao parcial")
    if depois.convention != "total":
        mensagens.append("AFD resultante deve ser total")

    adicionados = set(depois.Q) - set(antes.Q)
    if len(adicionados) != 1:
        mensagens.append(f"Completação exige um sumidouro novo; obtidos {sorted(adicionados)}")
    sumidouro = next(iter(adicionados), None)
    if sumidouro is None:
        return mensagens

    ausentes = set(antes.pares_ausentes())
    alcance_antes = _alcance(antes)
    ausentes_alcancaveis = [par for par in ausentes if par[0] in alcance_antes]

    if exigir_alcancavel and not ausentes_alcancaveis:
        mensagens.append("T2a exige par ausente originado em estado alcancavel")
    if not exigir_alcancavel and ausentes_alcancaveis:
        mensagens.append(
            f"T2b rejeitada: existem pares ausentes em estados alcancaveis {ausentes_alcancaveis}"
        )
    if not ausentes and not exigir_alcancavel:
        mensagens.append("T2b exige pares ausentes em estados inalcancaveis")

    for par in ausentes:
        if depois.delta.get(par) != sumidouro:
            mensagens.append(f"Par ausente {par} nao foi completado com o sumidouro")
    for simbolo in depois.Sigma:
        if depois.delta.get((sumidouro, simbolo)) != sumidouro:
            mensagens.append(f"Sumidouro nao e absorvente para '{simbolo}'")

    alcance_depois = _alcance(depois)
    alcancavel = sumidouro in alcance_depois
    if exigir_alcancavel and not alcancavel:
        mensagens.append("T2a exige sumidouro alcancavel")
    if not exigir_alcancavel and alcancavel:
        mensagens.append("T2b exige sumidouro inalcancavel")

    if not _equivalente(antes, depois):
        mensagens.append(" linguagem alterada apos completação")
    return mensagens


def verificar_t2a(antes: AFDCanonico, depois: AFDCanonico) -> VerificacaoTransformacao:
    mensagens = _verificar_completação(antes, depois, exigir_alcancavel=True)
    return _resultado("T2a", mensagens, not mensagens)


def verificar_t2b(antes: AFDCanonico, depois: AFDCanonico) -> VerificacaoTransformacao:
    mensagens = _verificar_completação(antes, depois, exigir_alcancavel=False)
    return _resultado("T2b", mensagens, not mensagens)


def verificar_t3(antes: AFDCanonico, depois: AFDCanonico) -> VerificacaoTransformacao:
    """Duplicacao de estado equivalente."""
    mensagens: list[str] = []
    adicionados = set(depois.Q) - set(antes.Q)
    if not adicionados:
        mensagens.append("T3 exige pelo menos um estado adicionado")
    if not _equivalente(antes, depois):
        mensagens.append(" linguagem alterada apos T3")

    duplicata_encontrada = False
    for estado in adicionados:
        for original in antes.Q:
            if estado in depois.Q and estados_equivalentes(depois, original, estado):
                duplicata_encontrada = True
                break
        if duplicata_encontrada:
            break
    if not duplicata_encontrada:
        mensagens.append("Nenhum estado adicionado e equivalente a um estado original")
    return _resultado("T3", mensagens, not mensagens)


def verificar_t4(antes: AFDCanonico, depois: AFDCanonico) -> VerificacaoTransformacao:
    """Renomeacao/reordenacao preservando a linguagem."""
    mensagens: list[str] = []
    if len(antes.Q) != len(depois.Q):
        mensagens.append("T4 exige a mesma quantidade de estados")
    if len(antes.Sigma) != len(depois.Sigma):
        mensagens.append("T4 exige a mesma quantidade de simbolos")
    if mensagens:
        return _resultado("T4", mensagens, False)

    if set(antes.Sigma) == set(depois.Sigma):
        if not _equivalente(antes, depois):
            mensagens.append(" linguagem alterada apos T4")
    # Com simbolos renomeados, a bijeção verificada abaixo e a prova de
    # isomorfismo; o produto rotulado nao se aplica diretamente.

    encontrado = False
    outros_estados = [estado for estado in depois.Q if estado != depois.q0]
    for perm_estados in permutations(outros_estados):
        mapa_estados = {antes.q0: depois.q0}
        mapa_estados.update(zip((e for e in antes.Q if e != antes.q0), perm_estados))
        for perm_simbolos in permutations(depois.Sigma):
            mapa_simbolos = dict(zip(antes.Sigma, perm_simbolos))
            transicoes_ok = all(
                depois.delta.get(
                    (mapa_estados[origem], mapa_simbolos[simbolo])
                )
                == mapa_estados.get(destino)
                for (origem, simbolo), destino in antes.delta.items()
            )
            finais_ok = {mapa_estados[f] for f in antes.F} == set(depois.F)
            if transicoes_ok and finais_ok:
                encontrado = True
                break
        if encontrado:
            break
    if not encontrado:
        mensagens.append("Nao existe renomeacao de estados/simbolos que preserve delta")
    return _resultado("T4", mensagens, not mensagens)
