"""Motor simbólico formal para validação, análise estrutural e simulação de AFDs."""

from __future__ import annotations

from collections import defaultdict, deque
from typing import Iterable

from .afd_models import (
    EspecificacaoAFD,
    PassoSimulacao,
    ProblemaEstrutural,
    ResultadoSimulacao,
    ResultadoValidacao,
    Transicao,
)

SIMBOLOS_EPSILON = {"", "ε", "eps", "epsilon", "λ"}


class AFD:
    """Representação formal e executável de um Autômato Finito Determinístico M = (Q, Σ, δ, q0, F)."""

    def __init__(
        self,
        estados: Iterable[str],
        alfabeto: Iterable[str],
        transicoes: Iterable[Transicao] | dict[tuple[str, str], str],
        estado_inicial: str,
        estados_finais: Iterable[str],
        nome: str = "AFD",
        exigir_completude: bool = False,
    ) -> None:
        if isinstance(transicoes, dict):
            lista_transicoes = [
                Transicao(origem=orig, simbolo=simb, destino=dest)
                for (orig, simb), dest in transicoes.items()
            ]
        else:
            lista_transicoes = list(transicoes)

        self.especificacao = EspecificacaoAFD(
            estados=list(estados),
            alfabeto=list(alfabeto),
            transicoes=lista_transicoes,
            estado_inicial=estado_inicial,
            estados_finais=list(estados_finais),
            nome=nome,
        )

        self.validacao = validar_especificacao_afd(self.especificacao)
        if not self.validacao.valido_como_afd:
            mensagens = "; ".join(e.mensagem for e in self.validacao.erros)
            raise ValueError(f"Especificação inválida para AFD: {mensagens}")
        if exigir_completude and not self.validacao.completo:
            faltantes = ", ".join(f"({q}, {a})" for q, a in self.validacao.transicoes_ausentes)
            raise ValueError(f"AFD incompleto. Transições ausentes: {faltantes}")

        self.estados: set[str] = set(self.especificacao.estados)
        self.alfabeto: set[str] = set(self.especificacao.alfabeto)
        self.estado_inicial: str = self.especificacao.estado_inicial
        self.estados_finais: set[str] = set(self.especificacao.estados_finais)
        self.nome: str = nome
        self.delta: dict[tuple[str, str], str] = {
            (t.origem, t.simbolo): t.destino for t in self.especificacao.transicoes
        }

    @classmethod
    def de_especificacao(
        cls,
        especificacao: EspecificacaoAFD,
        exigir_completude: bool = False,
    ) -> AFD:
        """Constrói um AFD validado a partir de uma EspecificacaoAFD."""
        return cls(
            estados=especificacao.estados,
            alfabeto=especificacao.alfabeto,
            transicoes=especificacao.transicoes,
            estado_inicial=especificacao.estado_inicial,
            estados_finais=especificacao.estados_finais,
            nome=especificacao.nome,
            exigir_completude=exigir_completude,
        )

    def eh_estado_final(self, estado: str) -> bool:
        """Indica se o estado informado pertence ao conjunto F de estados finais."""
        return estado in self.estados_finais

    def listar_estados_finais(self) -> list[str]:
        """Retorna os estados finais ordenados deterministicamente."""
        return sorted(self.estados_finais)

    def proximo_estado(self, estado_atual: str, simbolo: str) -> str | None:
        """Consulta δ(estado_atual, simbolo), retornando None se indefinida."""
        return self.delta.get((estado_atual, simbolo))

    def completar_com_estado_poco(self, nome_poco: str = "q_poco") -> AFD:
        """Retorna um novo AFD completo direcionando transições ausentes para um estado poço."""
        if self.validacao.completo:
            return AFD(
                estados=sorted(self.estados),
                alfabeto=sorted(self.alfabeto),
                transicoes=dict(self.delta),
                estado_inicial=self.estado_inicial,
                estados_finais=sorted(self.estados_finais),
                nome=f"{self.nome}_completo",
                exigir_completude=True,
            )

        poco = nome_poco
        sufixo = 1
        while poco in self.estados:
            poco = f"{nome_poco}_{sufixo}"
            sufixo += 1

        novos_estados = sorted(self.estados | {poco})
        novo_delta = dict(self.delta)
        for q in novos_estados:
            for a in sorted(self.alfabeto):
                if (q, a) not in novo_delta:
                    novo_delta[(q, a)] = poco

        return AFD(
            estados=novos_estados,
            alfabeto=sorted(self.alfabeto),
            transicoes=novo_delta,
            estado_inicial=self.estado_inicial,
            estados_finais=sorted(self.estados_finais),
            nome=f"{self.nome}_completo",
            exigir_completude=True,
        )

    def simular(self, palavra: str, aceitar_notacao_epsilon: bool = True) -> ResultadoSimulacao:
        """Simula a execução do AFD sobre uma palavra e retorna o passo a passo completo."""
        palavra_norm = normalizar_palavra(palavra, self.alfabeto, aceitar_notacao_epsilon)
        finais_ordenados = self.listar_estados_finais()

        if palavra_norm == "":
            aceita = self.eh_estado_final(self.estado_inicial)
            return ResultadoSimulacao(
                sucesso_execucao=True,
                palavra_original=palavra,
                palavra_normalizada="",
                aceita=aceita,
                estado_inicial=self.estado_inicial,
                estado_final_alcancado=self.estado_inicial,
                estados_finais=finais_ordenados,
                passos=[],
            )

        estado_atual = self.estado_inicial
        passos: list[PassoSimulacao] = []

        for idx, simbolo in enumerate(palavra_norm, start=1):
            if simbolo not in self.alfabeto:
                return ResultadoSimulacao(
                    sucesso_execucao=False,
                    palavra_original=palavra,
                    palavra_normalizada=palavra_norm,
                    aceita=False,
                    estado_inicial=self.estado_inicial,
                    estado_final_alcancado=None,
                    estados_finais=finais_ordenados,
                    passos=passos,
                    erro=(
                        f"Símbolo '{simbolo}' na posição {idx} não pertence ao alfabeto "
                        f"Σ = {{{', '.join(sorted(self.alfabeto))}}}."
                    ),
                )

            proximo = self.proximo_estado(estado_atual, simbolo)
            if proximo is None:
                return ResultadoSimulacao(
                    sucesso_execucao=False,
                    palavra_original=palavra,
                    palavra_normalizada=palavra_norm,
                    aceita=False,
                    estado_inicial=self.estado_inicial,
                    estado_final_alcancado=None,
                    estados_finais=finais_ordenados,
                    passos=passos,
                    erro=(
                        f"Transição indefinida δ({estado_atual}, '{simbolo}') no passo {idx}. "
                        "Este AFD está incompleto; complete-o (ex.: com estado poço) para simular qualquer palavra."
                    ),
                )

            passos.append(
                PassoSimulacao(
                    passo=idx,
                    simbolo=simbolo,
                    estado_origem=estado_atual,
                    estado_destino=proximo,
                )
            )
            estado_atual = proximo

        aceita = self.eh_estado_final(estado_atual)
        return ResultadoSimulacao(
            sucesso_execucao=True,
            palavra_original=palavra,
            palavra_normalizada=palavra_norm,
            aceita=aceita,
            estado_inicial=self.estado_inicial,
            estado_final_alcancado=estado_atual,
            estados_finais=finais_ordenados,
            passos=passos,
        )

    def simular_lote(self, palavras: Iterable[str]) -> list[ResultadoSimulacao]:
        """Simula múltiplas palavras em sequência."""
        return [self.simular(p) for p in palavras]

    def formatar_definicao_formal(self) -> str:
        """Retorna a definição formal M = (Q, Σ, δ, q0, F) em formato legível."""
        estados_str = ", ".join(sorted(self.estados))
        alfabeto_str = ", ".join(sorted(self.alfabeto))
        finais_str = ", ".join(self.listar_estados_finais())
        linhas = [
            f"AFD {self.nome}: M = (Q, Σ, δ, q0, F)",
            f"- Q = {{{estados_str}}}",
            f"- Σ = {{{alfabeto_str}}}",
            f"- q0 = {self.estado_inicial}",
            f"- F = {{{finais_str}}}",
            "- δ (transições):",
        ]
        for (orig, simb), dest in sorted(self.delta.items()):
            linhas.append(f"  δ({orig}, {simb}) = {dest}")
        return "\n".join(linhas)


def normalizar_palavra(
    palavra: str,
    alfabeto: set[str] | None = None,
    aceitar_notacao_epsilon: bool = True,
) -> str:
    """Converte notações usuais de palavra vazia ('ε', 'eps', 'epsilon') em ''."""
    if palavra == "":
        return ""
    if aceitar_notacao_epsilon and palavra.strip() in SIMBOLOS_EPSILON:
        if alfabeto is None or palavra.strip() not in alfabeto:
            return ""
    return palavra


def validar_especificacao_afd(spec: EspecificacaoAFD) -> ResultadoValidacao:
    """Executa validação estrutural completa de uma especificação de AFD.

    Verifica:
    - Conjunto de estados Q (não vazio, sem nomes vazios, duplicatas);
    - Alfabeto Σ (não vazio, símbolos unitários, sem ε);
    - Estado inicial q0 ∈ Q;
    - Estados finais F ⊆ Q;
    - Referências das transições em Q e Σ;
    - Ausência de transições ε;
    - Determinismo (no máximo 1 destino por par (estado, símbolo));
    - Completude (exatamente 1 destino para todo (q, a) ∈ Q × Σ);
    - Estados inalcançáveis a partir de q0.
    """
    erros: list[ProblemaEstrutural] = []
    avisos: list[ProblemaEstrutural] = []

    estados_limpos = [e.strip() for e in spec.estados]
    if not estados_limpos:
        erros.append(
            ProblemaEstrutural(
                codigo="ESTADOS_VAZIO",
                severidade="erro",
                mensagem="O conjunto de estados Q não pode ser vazio.",
            )
        )
    if any(e == "" for e in estados_limpos):
        erros.append(
            ProblemaEstrutural(
                codigo="ESTADO_NOME_VAZIO",
                severidade="erro",
                mensagem="Existe um estado com nome vazio em Q.",
            )
        )
    if len(set(estados_limpos)) != len(estados_limpos):
        avisos.append(
            ProblemaEstrutural(
                codigo="ESTADOS_DUPLICADOS",
                severidade="aviso",
                mensagem="O conjunto Q contém nomes de estados repetidos; duplicatas foram desconsideradas.",
            )
        )
    conjunto_q = {e for e in estados_limpos if e != ""}

    alfabeto_limpo = [a.strip() for a in spec.alfabeto]
    if not alfabeto_limpo:
        erros.append(
            ProblemaEstrutural(
                codigo="ALFABETO_VAZIO",
                severidade="erro",
                mensagem="O alfabeto Σ não pode ser vazio.",
            )
        )
    for simb in alfabeto_limpo:
        if simb in SIMBOLOS_EPSILON:
            erros.append(
                ProblemaEstrutural(
                    codigo="SIMBOLO_EPSILON_NO_ALFABETO",
                    severidade="erro",
                    mensagem=f"O símbolo '{simb}' representa a palavra vazia ε e não pode pertencer ao alfabeto Σ.",
                )
            )
        elif len(simb) != 1:
            erros.append(
                ProblemaEstrutural(
                    codigo="SIMBOLO_MULTI_CARACTERE",
                    severidade="erro",
                    mensagem=f"O símbolo '{simb}' em Σ deve possuir exatamente 1 caractere para simulação sem ambiguidade.",
                )
            )
    if len(set(alfabeto_limpo)) != len(alfabeto_limpo):
        avisos.append(
            ProblemaEstrutural(
                codigo="ALFABETO_DUPLICADO",
                severidade="aviso",
                mensagem="O alfabeto Σ contém símbolos repetidos; duplicatas foram desconsideradas.",
            )
        )
    conjunto_sigma = {a for a in alfabeto_limpo if a not in SIMBOLOS_EPSILON}

    q0 = spec.estado_inicial.strip()
    if not q0:
        erros.append(
            ProblemaEstrutural(
                codigo="ESTADO_INICIAL_VAZIO",
                severidade="erro",
                mensagem="O estado inicial q0 deve ser informado.",
            )
        )
    elif q0 not in conjunto_q:
        erros.append(
            ProblemaEstrutural(
                codigo="ESTADO_INICIAL_FORA_DE_Q",
                severidade="erro",
                mensagem=f"O estado inicial '{q0}' não pertence ao conjunto de estados Q.",
            )
        )

    finais_limpos = [f.strip() for f in spec.estados_finais if f.strip()]
    finais_invalidos = sorted({f for f in finais_limpos if f not in conjunto_q})
    if finais_invalidos:
        erros.append(
            ProblemaEstrutural(
                codigo="ESTADO_FINAL_FORA_DE_Q",
                severidade="erro",
                mensagem=f"Estado(s) final(is) fora de Q: {', '.join(finais_invalidos)}.",
                detalhes={"estados_invalidos": finais_invalidos},
            )
        )
    finais_validos = sorted({f for f in finais_limpos if f in conjunto_q})
    if not finais_validos and not finais_invalidos:
        avisos.append(
            ProblemaEstrutural(
                codigo="SEM_ESTADOS_FINAIS",
                severidade="aviso",
                mensagem="O conjunto F de estados finais está vazio; nenhuma palavra será aceita.",
            )
        )

    destinos_por_par: dict[tuple[str, str], list[str]] = defaultdict(list)
    deterministico = True

    for t in spec.transicoes:
        orig = t.origem.strip()
        simb = t.simbolo.strip()
        dest = t.destino.strip()

        if orig not in conjunto_q:
            erros.append(
                ProblemaEstrutural(
                    codigo="TRANSICAO_ORIGEM_INVALIDA",
                    severidade="erro",
                    mensagem=f"Transição δ({orig}, {simb})={dest} usa estado de origem '{orig}' fora de Q.",
                )
            )
        if dest not in conjunto_q:
            erros.append(
                ProblemaEstrutural(
                    codigo="TRANSICAO_DESTINO_INVALIDO",
                    severidade="erro",
                    mensagem=f"Transição δ({orig}, {simb})={dest} usa estado de destino '{dest}' fora de Q.",
                )
            )
        if simb in SIMBOLOS_EPSILON:
            deterministico = False
            erros.append(
                ProblemaEstrutural(
                    codigo="TRANSICAO_EPSILON",
                    severidade="erro",
                    mensagem=f"Transição vazia/ε detectada em δ({orig}, '{simb}')={dest}. AFDs não permitem transições ε.",
                )
            )
        elif simb not in conjunto_sigma:
            erros.append(
                ProblemaEstrutural(
                    codigo="TRANSICAO_SIMBOLO_FORA_DE_SIGMA",
                    severidade="erro",
                    mensagem=f"Transição δ({orig}, {simb})={dest} usa símbolo '{simb}' fora do alfabeto Σ.",
                )
            )

        if orig in conjunto_q and simb in conjunto_sigma and dest in conjunto_q:
            destinos_por_par[(orig, simb)].append(dest)

    conflitos: dict[tuple[str, str], list[str]] = {}
    for par, lista_dest in sorted(destinos_por_par.items()):
        destinos_unicos = sorted(set(lista_dest))
        if len(destinos_unicos) > 1:
            deterministico = False
            conflitos[par] = destinos_unicos
            erros.append(
                ProblemaEstrutural(
                    codigo="NAO_DETERMINISMO",
                    severidade="erro",
                    mensagem=(
                        f"Violação de determinismo: o par ({par[0]}, '{par[1]}') possui múltiplas transições "
                        f"para {{{', '.join(destinos_unicos)}}}."
                    ),
                    detalhes={"par": par, "destinos": destinos_unicos},
                )
            )
        elif len(lista_dest) > 1:
            avisos.append(
                ProblemaEstrutural(
                    codigo="TRANSICAO_REDUNDANTE",
                    severidade="aviso",
                    mensagem=f"A transição δ({par[0]}, '{par[1]}') = {destinos_unicos[0]} foi declarada mais de uma vez.",
                )
            )

    transicoes_ausentes: list[tuple[str, str]] = []
    for q in sorted(conjunto_q):
        for a in sorted(conjunto_sigma):
            if (q, a) not in destinos_por_par:
                transicoes_ausentes.append((q, a))

    completo = bool(conjunto_q and conjunto_sigma and len(transicoes_ausentes) == 0)
    if conjunto_q and conjunto_sigma and transicoes_ausentes:
        pares_fmt = ", ".join(f"({q}, {a})" for q, a in transicoes_ausentes[:8])
        extra = f" (+{len(transicoes_ausentes) - 8} restantes)" if len(transicoes_ausentes) > 8 else ""
        avisos.append(
            ProblemaEstrutural(
                codigo="AFD_INCOMPLETO",
                severidade="aviso",
                mensagem=(
                    f"AFD incompleto: faltam {len(transicoes_ausentes)} transição(ões) em Q × Σ: "
                    f"{pares_fmt}{extra}."
                ),
                detalhes={"ausentes": transicoes_ausentes},
            )
        )

    estados_inalcancaveis: list[str] = []
    if q0 in conjunto_q:
        adj: dict[str, list[str]] = defaultdict(list)
        for (orig, _), lista_dest in destinos_por_par.items():
            adj[orig].extend(lista_dest)

        visitados = {q0}
        fila = deque([q0])
        while fila:
            atual = fila.popleft()
            for prox in adj.get(atual, []):
                if prox not in visitados:
                    visitados.add(prox)
                    fila.append(prox)

        estados_inalcancaveis = sorted(conjunto_q - visitados)
        if estados_inalcancaveis:
            avisos.append(
                ProblemaEstrutural(
                    codigo="ESTADOS_INALCANCAVEIS",
                    severidade="aviso",
                    mensagem=f"Estado(s) inalcançável(is) a partir de '{q0}': {', '.join(estados_inalcancaveis)}.",
                    detalhes={"estados": estados_inalcancaveis},
                )
            )

    valido_como_afd = len(erros) == 0 and deterministico
    return ResultadoValidacao(
        valido_como_afd=valido_como_afd,
        deterministico=deterministico,
        completo=completo,
        erros=erros,
        avisos=avisos,
        transicoes_ausentes=transicoes_ausentes,
        conflitos_nao_deterministicos=conflitos,
        estados_inalcancaveis=estados_inalcancaveis,
        estados_finais_validos=finais_validos,
    )
