"""Equivalencia exata de AFDs por BFS no produto dos estados."""

from __future__ import annotations

from collections import deque

from .model import AFDCanonico, escolher_nome_sumidouro, json_copy


def _normalizar_para_alfabeto(
    afd: AFDCanonico, alfabeto: tuple[str, ...]
) -> AFDCanonico:
    """Normaliza para total e estende Sigma quando politica de uniao e adotada."""
    base = afd.normalizar()
    faltantes = tuple(simbolo for simbolo in alfabeto if simbolo not in base.Sigma)
    if not faltantes:
        return base
    nome = escolher_nome_sumidouro(base.Q)
    Q = base.Q + (nome,)
    Sigma = tuple(sorted(set(base.Sigma) | set(alfabeto)))
    delta = dict(base.delta)
    for estado in base.Q:
        for simbolo in faltantes:
            delta[(estado, simbolo)] = nome
    for simbolo in Sigma:
        delta[(nome, simbolo)] = nome
    return AFDCanonico(
        spec_id=base.spec_id,
        kind="afd_valid",
        convention="total",
        Q=Q,
        Sigma=Sigma,
        q0=base.q0,
        F=base.F,
        delta=delta,
        epsilon_transitions=base.epsilon_transitions,
        claimed_language=base.claimed_language,
        claimed_transition_count=base.claimed_transition_count,
        explanation_requirements=base.explanation_requirements,
        documento_original=json_copy(base.documento_original),
        sumidouro=nome,
        normalizado_de=base.normalizado_de or base.spec_id,
    )


def _produto_bfs(
    esquerda: AFDCanonico, direita: AFDCanonico, inicio: tuple[str, str]
) -> tuple[bool, str | None]:
    alfabeto = tuple(sorted(esquerda.Sigma))
    fila: deque[tuple[str, str, str]] = deque([(inicio[0], inicio[1], "")])
    visitados: set[tuple[str, str]] = {inicio}

    while fila:
        pe, pd, palavra = fila.popleft()
        aceita_e = pe in esquerda.F
        aceita_d = pd in direita.F
        if aceita_e != aceita_d:
            return False, palavra
        for simbolo in alfabeto:
            proximo_e = esquerda.delta.get((pe, simbolo))
            proximo_d = direita.delta.get((pd, simbolo))
            if proximo_e is None or proximo_d is None:
                continue
            par = (proximo_e, proximo_d)
            if par in visitados:
                continue
            visitados.add(par)
            fila.append((proximo_e, proximo_d, palavra + simbolo))
    return True, None


def afds_equivalentes(
    primeiro: AFDCanonico,
    segundo: AFDCanonico,
    *,
    politica_alfabetos: str = "exigir_iguais",
) -> tuple[bool, str | None]:
    """Compara linguagens. Retorna (equivalentes, menor_contraexemplo)."""
    if politica_alfabetos == "exigir_iguais":
        if set(primeiro.Sigma) != set(segundo.Sigma):
            raise ValueError(
                "Alfabetos diferentes; use politica_alfabetos='uniao' com sumidouro implicito"
            )
        esq = primeiro.normalizar()
        dir_ = segundo.normalizar()
    elif politica_alfabetos == "uniao":
        alfabeto = tuple(sorted(set(primeiro.Sigma) | set(segundo.Sigma)))
        esq = _normalizar_para_alfabeto(primeiro, alfabeto)
        dir_ = _normalizar_para_alfabeto(segundo, alfabeto)
    else:
        raise ValueError(f"Politica desconhecida: {politica_alfabetos}")

    return _produto_bfs(esq, dir_, (esq.q0, dir_.q0))


def estados_equivalentes(afd: AFDCanonico, p: str, q: str) -> bool:
    """Verifica se dois estados tem o mesmo comportamento de aceitacao."""
    norma = afd.normalizar()
    if p not in norma.Q or q not in norma.Q:
        raise ValueError("Estados fornecidos nao pertencem ao AFD")
    equivalente, _ = _produto_bfs(norma, norma, (p, q))
    return equivalente
