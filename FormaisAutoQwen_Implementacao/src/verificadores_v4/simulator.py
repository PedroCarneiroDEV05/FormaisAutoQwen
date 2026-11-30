"""Simulacao formal e planejamento deterministico de S1/S2/S3."""

from __future__ import annotations

from collections import deque
from dataclasses import dataclass
from itertools import product
from typing import Literal

from .model import AFDCanonico, SimulacaoResultado

Classe = Literal["positive", "negative"]
SEM_ACCEPTING = "NO_NONEMPTY_ACCEPTING_WORD"
SEM_REJECTING = "NO_NONEMPTY_REJECTING_WORD"


@dataclass(frozen=True)
class SimulacaoPlanejada:
    simulation_role: Literal["epsilon", "positive", "negative"]
    search_intent: Literal["epsilon", "positive", "negative"]
    palavra: str
    expected_result: Literal["ACEITA", "REJEITADA"]
    coverage_class: Literal["epsilon", "positive", "negative"]
    coverage_limitation: str | None
    resultado: SimulacaoResultado

    def como_metadados(self) -> dict[str, object]:
        return {
            "simulation_role": self.simulation_role,
            "search_intent": self.search_intent,
            "palavra": self.palavra,
            "expected_result": self.expected_result,
            "coverage_class": self.coverage_class,
            "coverage_limitation": self.coverage_limitation,
        }


def simular_palavra(afd: AFDCanonico, palavra: str) -> SimulacaoResultado:
    """Executa a simulacao formal no AFD normalizado."""
    return afd.simular(palavra)


def _pertence(resultado: SimulacaoResultado, classe: Classe) -> bool:
    return resultado.aceita if classe == "positive" else not resultado.aceita


def buscar_menor_nao_vazia(
    afd: AFDCanonico, classe: Classe, excluir: str | None = None
) -> str | None:
    """Operacao A: BFS sobre (estado, consumed), shortlex, com reconstrucao."""
    norma = afd.normalizar()
    inicio = (norma.q0, False)
    fila: deque[tuple[str, bool, str]] = deque([(norma.q0, False, "")])
    visitados: set[tuple[str, bool]] = {inicio}

    while fila:
        estado, consumed, palavra = fila.popleft()
        for simbolo in sorted(norma.Sigma):
            destino = norma.delta.get((estado, simbolo))
            if destino is None:
                continue
            chave = (destino, True)
            if chave in visitados:
                continue
            visitados.add(chave)
            nova_palavra = palavra + simbolo
            if _pertence(norma.simular(nova_palavra), classe) and nova_palavra != excluir:
                return nova_palavra
            fila.append((destino, True, nova_palavra))
    return None


def enumerar_shortlex(
    afd: AFDCanonico, classe: Classe, excluir: str | None = None, limite: int | None = None
) -> str | None:
    """Operacao B: enumera shortlex ate limite derivado do tamanho do AFD.

    Demonstracao da cota. Seja M o AFD normalizado, total, com n = |Q| e
    alfabeto nao vazio. Seja C a classe desejada: aceitacao ou rejeicao.

    Lema 1. Se existe pelo menos uma palavra nao vazia em C, a menor delas tem
    comprimento <= n. Prova: se |w| > n, os n+1 estados visitados nos prefixos
    de w (inclusive q0) repetem-se em posicoes i < j, com j-i <= n. Remover o
    trecho entre i e j preserva o estado final, logo preserva C; a palavra
    resultante ainda e nao vazia porque |w|-(j-i) >= |w|-n > 0, e e menor que
    w, contradizendo a minimalidade.

    Lema 2. Se existem pelo menos duas palavras nao vazias distintas em C, a
    segunda menor em shortlex tem comprimento <= 2n. Prova: sejam w1 a menor e
    w2 a segunda. Pelo Lema 1, |w1| <= n. Suponha |w2| > 2n. Nos primeiros n+1
    estados de w2 ha repeticao em i < j <= n; remova o ciclo de comprimento
    j-i <= n. A palavra reduzida pertence a C, e seu comprimento e
    |w2|-(j-i) > 2n-n = n > 0. Pela minimalidade de w2, a unica palavra de C
    mais curta que w2 e w1; logo a reduzida e w1. Entao w2 e w1 com um ciclo de
    comprimento <= n inserido, de modo que |w2| <= |w1|+n <= 2n, contradizendo
    a suposicao.

    A cota 2n+1 e, portanto, segura. A ordem shortlex nao e usada na prova da
    cota: ela apenas define qual palavra recebe o nome de "segunda". A prova
    vale para aceitacao e rejeicao, inclusive quando q0 pertence a C, e nao
    depende da ordem escolhida para os simbolos. Palavras vazias ficam com S1.
    """
    norma = afd.normalizar()
    simbolos = sorted(norma.Sigma)
    if not simbolos:
        return None
    if limite is None:
        limite = 2 * len(norma.Q) + 1
    for tamanho in range(1, limite + 1):
        for combinacao in product(simbolos, repeat=tamanho):
            palavra = "".join(combinacao)
            if palavra == excluir:
                continue
            if _pertence(afd.simular(palavra), classe):
                return palavra


def _resultado_para(
    afd: AFDCanonico,
    palavra: str,
    role: Literal["epsilon", "positive", "negative"],
    intent: Literal["epsilon", "positive", "negative"],
    limitacao: str | None,
) -> SimulacaoPlanejada:
    resultado = afd.simular(palavra)
    classe_real: Literal["epsilon", "positive", "negative"] = (
        "epsilon" if palavra == "" else ("positive" if resultado.aceita else "negative")
    )
    return SimulacaoPlanejada(
        simulation_role=role,
        search_intent=intent,
        palavra=palavra,
        expected_result="ACEITA" if resultado.aceita else "REJEITADA",
        coverage_class=classe_real,
        coverage_limitation=limitacao,
        resultado=resultado,
    )


def planejar_simulacoes(afd: AFDCanonico) -> tuple[SimulacaoPlanejada, ...]:
    """Gera S1, S2 e S3 conforme as regras finais do planejamento V4."""
    s1 = _resultado_para(afd, "", "epsilon", "epsilon", None)

    aceita_nao_vazia = buscar_menor_nao_vazia(afd, "positive")
    rejeita_nao_vazia = buscar_menor_nao_vazia(afd, "negative")
    tem_aceita = aceita_nao_vazia is not None
    tem_rejeita = rejeita_nao_vazia is not None

    if tem_aceita:
        s2_palavra = aceita_nao_vazia
        s2_lim = None
        s2_role: Literal["positive", "negative"] = "positive"
    else:
        s2_palavra = rejeita_nao_vazia
        s2_lim = SEM_ACCEPTING
        s2_role = "negative"
    if s2_palavra is None:
        raise RuntimeError("Nao existe palavra nao vazia em nenhuma classe")

    s2 = _resultado_para(afd, s2_palavra, s2_role, "positive", s2_lim)

    if tem_rejeita:
        s3_palavra = buscar_menor_nao_vazia(afd, "negative", excluir=s2_palavra)
        if s3_palavra is None:
            # A deduplicacao por configuracao pode ter descartado a segunda palavra.
            # A Operacao B enumera shortlex sem essa deduplicacao.
            s3_palavra = enumerar_shortlex(afd, "negative", excluir=s2_palavra)
        if s3_palavra is not None:
            s3_role: Literal["positive", "negative"] = "negative"
            s3_lim = SEM_ACCEPTING if not tem_aceita else None
        else:
            # Fallback defensivo: classe rejeitante tem uma unica palavra nao vazia.
            s3_palavra = enumerar_shortlex(afd, "positive", excluir=s2_palavra)
            s3_role = "positive"
            s3_lim = None
    else:
        s3_palavra = enumerar_shortlex(afd, "positive", excluir=s2_palavra)
        s3_role = "positive"
        s3_lim = SEM_REJECTING

    if s3_palavra is None:
        raise RuntimeError("Nao foi possivel encontrar segunda palavra nao vazia distinta")

    s3 = _resultado_para(afd, s3_palavra, s3_role, "negative", s3_lim)
    return (s1, s2, s3)
