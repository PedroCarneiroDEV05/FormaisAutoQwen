"""Base de conhecimento formal confiável para o tutor FormaisAutoQwen V4.

Mantém definições matematicamente verificadas de Linguagens Formais e Autômatos
separadas dos pesos do modelo neural, reutilizando o motor simbólico determinístico
para exemplos e simulações de palavras.
"""

from __future__ import annotations

import re
import unicodedata
from dataclasses import dataclass

from .afd_engine import AFD
from .afd_models import EspecificacaoAFD, ResultadoSimulacao, Transicao

ESPECIFICACAO_AFD_TERMINA_EM_1 = EspecificacaoAFD(
    nome="AFD_Binario_Termina_Em_1",
    estados=["q0", "q1"],
    alfabeto=["0", "1"],
    estado_inicial="q0",
    estados_finais=["q1"],
    transicoes=[
        Transicao("q0", "0", "q0"),
        Transicao("q0", "1", "q1"),
        Transicao("q1", "0", "q0"),
        Transicao("q1", "1", "q1"),
    ],
)


@dataclass(frozen=True)
class ConceitoFormal:
    """Entrada estruturada e verificada de conhecimento formal."""

    id: str
    titulo: str
    definicao_formal: str
    explicacao: str
    exemplo: str | None = None
    termos_obrigatorios: tuple[str, ...] = ()
    termos_proibidos: tuple[str, ...] = ()
    termos_intencao: tuple[str, ...] = ()

    def formatar_resposta(self) -> str:
        """Formata o conhecimento formal validado de forma clara e didática."""
        partes = [
            f"[Conhecimento Formal Validado — {self.titulo}]",
            self.definicao_formal,
            self.explicacao,
        ]
        if self.exemplo:
            partes.append(f"Exemplo verificado:\n{self.exemplo}")
        return "\n\n".join(partes)


@dataclass(frozen=True)
class ResultadoConsultaConhecimento:
    """Resultado da consulta à base formal ou simulação simbólica."""

    encontrado: bool
    origem: str  # "conhecimento_formal" | "simbolico"
    titulo: str
    texto_formal: str
    contexto_para_llm: str
    termos_obrigatorios: tuple[str, ...] = ()
    termos_proibidos: tuple[str, ...] = ()
    termos_intencao: tuple[str, ...] = ()


def normalizar_texto(texto: str) -> str:
    """Remove acentos e normaliza para minúsculas mantendo símbolos matemáticos úteis."""
    nfkd = unicodedata.normalize("NFKD", texto)
    sem_acentos = "".join(ch for ch in nfkd if not unicodedata.combining(ch))
    return re.sub(r"\s+", " ", sem_acentos.lower()).strip()


def obter_afd_termina_em_1() -> AFD:
    """Instancia o AFD canônico que reconhece palavras binárias terminadas em 1."""
    return AFD.de_especificacao(ESPECIFICACAO_AFD_TERMINA_EM_1, exigir_completude=True)


def _formatar_exemplo_termina_em_1() -> str:
    afd = obter_afd_termina_em_1()
    exemplos_palavras = ["1101", "100", "111", "000"]
    linhas_eval: list[str] = []
    for palavra in exemplos_palavras:
        res = afd.simular(palavra)
        estado_fim = res.estado_final_alcancado or res.estado_inicial
        status = "aceita" if res.aceita else "rejeitada"
        motivo = (
            f"termina em '{estado_fim}' ∈ F"
            if res.aceita
            else f"termina em '{estado_fim}' ∉ F"
        )
        caminho = (
            " → ".join([res.estado_inicial] + [p.estado_destino for p in res.passos])
            if res.passos
            else estado_fim
        )
        linhas_eval.append(f"- {palavra}: {status} ({caminho}, {motivo})")

    return (
        "AFD que reconhece palavras binárias terminadas em 1:\n"
        "- Q = {q0, q1}\n"
        "- Σ = {0, 1}\n"
        "- Estado inicial: q0\n"
        "- F = {q1}\n"
        "- Transições:\n"
        "  • δ(q0, 0) = q0\n"
        "  • δ(q0, 1) = q1\n"
        "  • δ(q1, 0) = q0\n"
        "  • δ(q1, 1) = q1\n"
        "Exemplos de execução:\n" + "\n".join(linhas_eval)
    )


CONCEITOS_FORMAIS: dict[str, ConceitoFormal] = {
    "afd_definicao": ConceitoFormal(
        id="afd_definicao",
        titulo="Autômato Finito Determinístico (AFD)",
        definicao_formal=(
            "Um Autômato Finito Determinístico (AFD) é uma quíntupla formal "
            "M = (Q, Σ, δ, q0, F), em que:\n"
            "- Q é um conjunto finito e não vazio de estados;\n"
            "- Σ é o alfabeto finito de símbolos de entrada;\n"
            "- δ: Q × Σ → Q é a função de transição total;\n"
            "- q0 ∈ Q é o estado inicial;\n"
            "- F ⊆ Q é o conjunto de estados finais (de aceitação)."
        ),
        explicacao=(
            "Condição de determinismo: para cada par (q, a) ∈ Q × Σ, existe exatamente "
            "um único próximo estado δ(q, a) ∈ Q. Não há ambiguidade na escolha do "
            "próximo estado e não há transições vazias (ε)."
        ),
        termos_obrigatorios=("Q", "Σ", "δ", "q0", "F"),
        termos_proibidos=(
            "quatro componentes",
            "kadanoff",
            "Q ∪ {ε}",
            "quipartilha",
            "m = (f",
            "alfabe;",
            "conteudo esperado",
        ),
        termos_intencao=("quintupla", "estados", "alfabeto", "transicao"),
    ),
    "afd_componentes": ConceitoFormal(
        id="afd_componentes",
        titulo="Os Cinco Componentes de um AFD",
        definicao_formal=(
            "Um AFD é definido pela quíntupla M = (Q, Σ, δ, q0, F):\n"
            "1. Q: conjunto finito e não vazio de estados;\n"
            "2. Σ: alfabeto finito de símbolos de entrada;\n"
            "3. δ: Q × Σ → Q, função de transição total que mapeia (estado atual, símbolo) "
            "em um único próximo estado;\n"
            "4. q0 ∈ Q: estado inicial onde a computação começa;\n"
            "5. F ⊆ Q: conjunto de estados finais (ou de aceitação)."
        ),
        explicacao=(
            "Uma palavra w ∈ Σ* é aceita por M se, partindo de q0 e consumindo todos os "
            "símbolos de w segundo δ, o autômato termina em algum estado pertencente a F."
        ),
        termos_obrigatorios=("Q", "Σ", "δ", "q0", "F"),
        termos_proibidos=("quatro componentes", "conteudo esperado"),
        termos_intencao=("componentes", "quintupla", "q0", "estados finais"),
    ),
    "afd_determinismo_porque": ConceitoFormal(
        id="afd_determinismo_porque",
        titulo="Por que um AFD é Determinístico",
        definicao_formal=(
            "Um AFD é determinístico porque sua função de transição δ: Q × Σ → Q associa "
            "cada par (estado atual q, símbolo lido a) a exatamente um único próximo estado."
        ),
        explicacao=(
            "Isso garante que, em qualquer etapa da leitura de uma palavra, não existe "
            "dúvida sobre qual caminho seguir:\n"
            "- Não há duas transições saindo do mesmo estado com o mesmo símbolo;\n"
            "- Em um AFD completo, sempre existe uma transição definida para todo símbolo de Σ;\n"
            "- A execução de qualquer palavra w ∈ Σ* produz um único percurso bem definido, "
            "tornando a decisão de aceitação ou rejeição direta e sem retrocesso (backtracking)."
        ),
        termos_obrigatorios=("δ", "único"),
        termos_proibidos=("múltiplos valores", "conteudo esperado"),
        termos_intencao=("determinismo", "deterministico", "caminho", "duvida", "proximo estado"),
    ),
    "afd_determinismo_simples": ConceitoFormal(
        id="afd_determinismo_simples",
        titulo="Determinismo Explicado de Forma Simples",
        definicao_formal=(
            "Em linguagem simples, determinismo significa: 'dado o lugar onde você está e o "
            "próximo passo que você lê, só existe uma única direção possível para ir'."
        ),
        explicacao=(
            "Imagine um jogo de tabuleiro com regras rígidas: em cada casa (estado), para "
            "cada símbolo lido (como '0' ou '1'), há exatamente uma seta apontando para a "
            "próxima casa. Você nunca precisa escolher entre dois caminhos nem fica sem "
            "saber para onde ir.\n"
            "Formalmente, é isso que garante δ: Q × Σ → Q: um único próximo estado para cada "
            "par (estado, símbolo)."
        ),
        termos_obrigatorios=("única", "estado"),
        termos_proibidos=("quipartilha", "kadanoff", "conteudo esperado"),
        termos_intencao=("simples", "caminho", "direcao", "seta", "unico"),
    ),
    "afd_duas_transicoes": ConceitoFormal(
        id="afd_duas_transicoes",
        titulo="Consequência de Duas Transições para o Mesmo Símbolo",
        definicao_formal=(
            "Se um estado q possui duas ou mais transições definidas para o mesmo símbolo a "
            "(por exemplo, δ(q, a) levando a q1 e também a q2 com q1 ≠ q2), o autômato "
            "deixa de ser um AFD e passa a ser não determinístico (um AFN)."
        ),
        explicacao=(
            "Em um AFD, δ: Q × Σ → Q exige um único destino para cada par (q, a). "
            "Quando há ramificação para o mesmo símbolo, a função deixa de retornar um único "
            "estado e passa a retornar um conjunto de estados possíveis (δ: Q × Σ → P(Q)). "
            "Por isso, o validador estrutural do motor simbólico rejeita especificações com "
            "transições duplicadas como AFD inválido."
        ),
        termos_obrigatorios=("AFN", "δ"),
        termos_proibidos=("conteudo esperado",),
        termos_intencao=("nao deterministico", "afn", "unico", "duas", "ramificacao"),
    ),
    "afd_transicao_ausente": ConceitoFormal(
        id="afd_transicao_ausente",
        titulo="Transição Não Definida (AFD Incompleto e Estado Poço)",
        definicao_formal=(
            "Na definição formal clássica, um AFD tem função de transição total δ: Q × Σ → Q "
            "(todas as transições estão definidas). Quando uma especificação omite alguma "
            "transição (q, a), ela descreve um AFD parcial (incompleto)."
        ),
        explicacao=(
            "O que acontece na execução:\n"
            "- Em um AFD incompleto, se durante a leitura da palavra o autômato está em q e lê "
            "um símbolo a sem transição definida, a computação é interrompida e a palavra é "
            "rejeitada;\n"
            "- Para torná-lo completo sem alterar a linguagem reconhecida, redireciona-se toda "
            "transição ausente para um estado poço (não final, com laços para todos os símbolos "
            "de Σ), que absorve o restante da palavra e garante a rejeição."
        ),
        termos_obrigatorios=("estado poço", "rejeitada"),
        termos_proibidos=("conteudo esperado",),
        termos_intencao=("incompleto", "poco", "rejeitada", "ausente", "definida"),
    ),
    "afd_aceitacao_palavra": ConceitoFormal(
        id="afd_aceitacao_palavra",
        titulo="Critério de Aceitação de Palavra em um AFD",
        definicao_formal=(
            "Uma palavra w ∈ Σ* é aceita por um AFD M = (Q, Σ, δ, q0, F) se e somente se "
            "δ*(q0, w) ∈ F, isto é, se o estado alcançado após ler todos os símbolos de w "
            "pertencer ao conjunto de estados finais F."
        ),
        explicacao=(
            "Passar por um estado final no meio da palavra não basta: o que decide é o "
            "estado em que o autômato termina depois do último símbolo.\n"
            "- Se o estado final alcançado pertence a F: a palavra é ACEITA;\n"
            "- Se não pertence a F (ou se a computação falhar em um AFD incompleto): a palavra "
            "é REJEITADA;\n"
            "- Para a palavra vazia ε, ela é aceita se e somente se q0 ∈ F."
        ),
        termos_obrigatorios=("q0", "F"),
        termos_proibidos=("conteudo esperado",),
        termos_intencao=("aceita", "rejeitada", "ultimo", "final"),
    ),
    "afd_inicial_vs_final": ConceitoFormal(
        id="afd_inicial_vs_final",
        titulo="Diferença entre Estado Inicial e Estado Final",
        definicao_formal=(
            "No AFD M = (Q, Σ, δ, q0, F):\n"
            "- Estado inicial (q0 ∈ Q): é único e marca exatamente onde toda computação começa;\n"
            "- Estados finais (F ⊆ Q): é um conjunto (pode ter 0, 1 ou vários estados) que "
            "define onde a computação precisa terminar para que a palavra seja aceita."
        ),
        explicacao=(
            "Um mesmo estado pode ser simultaneamente inicial e final (q0 ∈ F), caso em que "
            "a palavra vazia ε é aceita. Se F = ∅, nenhuma palavra é aceita."
        ),
        termos_obrigatorios=("q0", "F"),
        termos_proibidos=("conteudo esperado",),
        termos_intencao=("inicial", "final", "comeca", "terminar"),
    ),
    "afd_passo_a_passo": ConceitoFormal(
        id="afd_passo_a_passo",
        titulo="Funcionamento de um AFD Passo a Passo",
        definicao_formal=(
            "A execução de um AFD M = (Q, Σ, δ, q0, F) sobre uma palavra w = a1 a2 ... an "
            "segue uma sequência determinística de 5 etapas:"
        ),
        explicacao=(
            "1. Início: posicione o autômato no estado inicial q0.\n"
            "2. Leitura: leia o próximo símbolo ai da palavra, da esquerda para a direita.\n"
            "3. Transição: aplique δ(estado_atual, ai) para obter o único próximo estado.\n"
            "4. Repetição: repita os passos 2 e 3 até consumir todos os símbolos de w.\n"
            "5. Decisão: ao terminar a palavra, verifique o estado alcançado — se estiver em F, "
            "a palavra é aceita; caso contrário, é rejeitada."
        ),
        termos_obrigatorios=("q0", "δ", "F"),
        termos_proibidos=("conteudo esperado",),
        termos_intencao=("passo", "estado", "simbolo", "decisao"),
    ),
    "afn_definicao": ConceitoFormal(
        id="afn_definicao",
        titulo="Autômato Finito Não Determinístico (AFN)",
        definicao_formal=(
            "Um Autômato Finito Não Determinístico (AFN) é uma quíntupla formal "
            "M = (Q, Σ, δ, q0, F), na qual:\n"
            "- Q é o conjunto finito de estados;\n"
            "- Σ é o alfabeto finito de entrada;\n"
            "- δ: Q × Σ → P(Q) é a função de transição (onde P(Q) é o conjunto das partes de Q);\n"
            "- q0 ∈ Q é o estado inicial;\n"
            "- F ⊆ Q é o conjunto de estados finais."
        ),
        explicacao=(
            "No AFN, para um mesmo par (q, a) ∈ Q × Σ, a função δ(q, a) retorna um "
            "subconjunto de estados possíveis (podendo haver zero, um ou vários destinos). "
            "Uma palavra é aceita se existir pelo menos um caminho de computação que "
            "termine em um estado de F.\n"
            "Observação: o AFN comum não possui transições vazias (ε); essas pertencem "
            "à variante AFN-ε, cuja função de transição é δ: Q × (Σ ∪ {ε}) → P(Q)."
        ),
        termos_obrigatorios=("P(Q)", "δ", "Q", "Σ"),
        termos_proibidos=("2^|Q|", "conteudo esperado"),
        termos_intencao=("nao deterministico", "afn", "p(q)", "multiplos", "subconjunto"),
    ),
    "afd_vs_afn": ConceitoFormal(
        id="afd_vs_afn",
        titulo="Diferença entre AFD e AFN",
        definicao_formal=(
            "A diferença fundamental está na função de transição δ:\n"
            "- No AFD: δ: Q × Σ → Q. Para cada estado e símbolo, há exatamente um único próximo estado.\n"
            "- No AFN: δ: Q × Σ → P(Q). Para cada estado e símbolo, pode haver múltiplos "
            "estados alcançáveis simultaneamente (ou nenhum, ∅)."
        ),
        explicacao=(
            "Em poder de reconhecimento, AFDs e AFNs são equivalentes: ambos reconhecem "
            "exatamente a classe das linguagens regulares (todo AFN pode ser convertido "
            "em um AFD equivalente). Além disso, não se deve confundir o AFN comum "
            "(sem transições ε) com a variante AFN-ε, que admite transições vazias."
        ),
        termos_obrigatorios=("P(Q)", "δ"),
        termos_proibidos=("2^|Q|", "não há diferenciação", "conteudo esperado"),
        termos_intencao=("diferenca", "afd", "afn", "p(q)"),
    ),
    "funcao_transicao": ConceitoFormal(
        id="funcao_transicao",
        titulo="Função de Transição (δ e δ*)",
        definicao_formal=(
            "Em um AFD, a função de transição é δ: Q × Σ → Q. Ela recebe dois argumentos:\n"
            "- o estado atual q ∈ Q;\n"
            "- o símbolo lido a ∈ Σ;\n"
            "e retorna o próximo estado único q' = δ(q, a) ∈ Q.\n"
            "(Em um AFN, δ: Q × Σ → P(Q) retorna o conjunto de próximos estados possíveis.)"
        ),
        explicacao=(
            "Diferença entre δ e δ* (função de transição estendida):\n"
            "- δ: Q × Σ → Q processa um único símbolo por vez;\n"
            "- δ*: Q × Σ* → Q processa uma palavra inteira w ∈ Σ*, definida indutivamente por:\n"
            "  • δ*(q, ε) = q (palavra vazia permanece no estado atual);\n"
            "  • δ*(q, wa) = δ(δ*(q, w), a) para w ∈ Σ* e a ∈ Σ."
        ),
        termos_obrigatorios=("Q × Σ → Q", "δ*"),
        termos_proibidos=("ε-δ", "múltiplos valores", "conteudo esperado"),
        termos_intencao=("transicao", "simbolo", "estado"),
    ),
    "delta_assinatura": ConceitoFormal(
        id="delta_assinatura",
        titulo="Significado de δ: Q × Σ → Q",
        definicao_formal=(
            "A notação δ: Q × Σ → Q indica que δ é uma função total cujo domínio é o "
            "produto cartesiano Q × Σ (pares ordenados de estado atual q ∈ Q e símbolo "
            "lido a ∈ Σ) e cujo contradomínio é o conjunto de estados Q."
        ),
        explicacao=(
            "Na prática, isso significa que para todo estado q ∈ Q e todo símbolo a ∈ Σ "
            "existe exatamente um único estado destino q' = δ(q, a) ∈ Q — garantindo "
            "que o autômato seja determinístico e completo."
        ),
        termos_obrigatorios=("Q", "Σ", "δ"),
        termos_proibidos=("conteudo esperado",),
        termos_intencao=("dominio", "contradominio", "produto cartesiano", "unico"),
    ),
    "afd_exemplo": ConceitoFormal(
        id="afd_exemplo",
        titulo="Exemplo Verificado de AFD",
        definicao_formal=(
            "Um exemplo clássico de AFD é o autômato M = (Q, Σ, δ, q0, F) que reconhece "
            "todas as palavras binárias sobre Σ = {0, 1} terminadas no símbolo 1."
        ),
        explicacao=(
            "O estado q0 representa que o último símbolo lido foi 0 (ou nenhum símbolo foi "
            "lido ainda), e q1 representa que o último símbolo lido foi 1. Como F = {q1}, "
            "a palavra é aceita se e somente se terminar em q1."
        ),
        exemplo=_formatar_exemplo_termina_em_1(),
        termos_obrigatorios=("q0", "q1", "0", "1"),
        termos_proibidos=("AFD vazio", "conteudo esperado"),
        termos_intencao=("exemplo", "q0", "q1"),
    ),
}


def _simular_no_afd_exemplo(palavra: str, passo_a_passo: bool) -> ResultadoConsultaConhecimento:
    """Executa o motor simbólico no AFD canônico de palavras binárias terminadas em 1."""
    afd = obter_afd_termina_em_1()
    res: ResultadoSimulacao = afd.simular(palavra)
    estado_fim = res.estado_final_alcancado or res.estado_inicial
    veredito = "ACEITA" if res.aceita else "REJEITADA"
    motivo = (
        f"porque o estado final da computação é '{estado_fim}', que pertence a F = {{q1}}."
        if res.aceita
        else f"porque o estado final da computação é '{estado_fim}', que não pertence a F = {{q1}}."
    )

    if passo_a_passo:
        texto = (
            "[Simulação Simbólica Determinística — AFD binário terminado em 1]\n"
            "AFD utilizado: Q = {q0, q1}, Σ = {0, 1}, inicial = q0, F = {q1}.\n\n"
            f"{res.explicacao_didatica()}\n\n"
            f"Conclusão: a palavra '{palavra}' é {veredito}, {motivo}"
        )
    else:
        caminho = (
            " → ".join([res.estado_inicial] + [p.estado_destino for p in res.passos])
            if res.passos
            else estado_fim
        )
        texto = (
            "[Simulação Simbólica Determinística — AFD binário terminado em 1]\n"
            f"A palavra '{palavra}' é **{veredito}** pelo AFD que reconhece palavras binárias "
            f"terminadas em 1, {motivo}\n\n"
            f"Trajetória de estados: {caminho}\n"
            f"{res.explicacao_didatica()}"
        )

    return ResultadoConsultaConhecimento(
        encontrado=True,
        origem="simbolico",
        titulo=f"Simulação da palavra '{palavra}'",
        texto_formal=texto,
        contexto_para_llm=texto,
        termos_obrigatorios=(palavra, veredito, estado_fim),
        termos_proibidos=("conteudo esperado",),
    )


SAUDACOES_COMUNS = frozenset(
    {
        "oi",
        "ola",
        "bom dia",
        "boa tarde",
        "boa noite",
        "tudo bem",
        "oi tudo bem",
        "ola tudo bem",
        "opa",
        "e ai",
    }
)


def eh_saudacao(pergunta: str) -> bool:
    """Identifica saudações simples sem conteúdo técnico de autômatos."""
    norm = normalizar_texto(pergunta).strip("?!.,;: ")
    return norm in SAUDACOES_COMUNS


def _contem_algum(texto_norm: str, termos: tuple[str, ...]) -> bool:
    return any(t in texto_norm for t in termos)


def consultar_conhecimento(
    pergunta: str,
    tem_afd_carregado: bool = False,
) -> ResultadoConsultaConhecimento | None:
    """Identifica a intenção da pergunta e retorna o conhecimento formal ou simulação."""
    p = normalizar_texto(pergunta)
    if not p:
        return None

    # Preserva consultas sobre um AFD já carregado pelo usuário no motor simbólico.
    if tem_afd_carregado and _contem_algum(
        p, ("atual", "carregado", "validacao", "ultima simulacao")
    ):
        return None

    # 1. Simulação ou aceitação de palavra binária explícita no AFD terminado em 1
    palavras_bin = re.findall(r"\b[01]{2,}\b", p)
    menciona_termina_1 = _contem_algum(
        p,
        (
            "terminadas em 1",
            "terminada em 1",
            "termina em 1",
            "mesmo afd",
            "simulacao",
            "simule",
            "passo a passo",
        ),
    )
    if palavras_bin and (menciona_termina_1 or "aceita" in p or "rejeita" in p):
        if menciona_termina_1 or not tem_afd_carregado:
            passo_a_passo = _contem_algum(p, ("simulacao", "simule", "passo a passo"))
            return _simular_no_afd_exemplo(palavras_bin[0], passo_a_passo=passo_a_passo)

    # 2. Diferença entre AFD e AFN
    if ("afd" in p and "afn" in p) or (
        "deterministico" in p and "nao deterministico" in p
    ):
        return _resultado_de_conceito(CONCEITOS_FORMAIS["afd_vs_afn"])

    # 3. Significado explícito da notação δ: Q × Σ → Q
    if ("q × σ" in p or "q x σ" in p or "q x sigma" in p or "q × sigma" in p) and (
        "δ" in p or "delta" in p
    ):
        return _resultado_de_conceito(CONCEITOS_FORMAIS["delta_assinatura"])

    # 4. Duas ou múltiplas transições para o mesmo símbolo
    if _contem_algum(p, ("duas transicoes", "dois caminhos", "multiplas transicoes", "varias transicoes")) or (
        "transicao" in p and _contem_algum(p, ("mesmo simbolo", "duas", "mais de uma"))
    ):
        return _resultado_de_conceito(CONCEITOS_FORMAIS["afd_duas_transicoes"])

    # 5. Transição não definida / ausente / AFD incompleto
    if ("transicao" in p or "transicoes" in p) and _contem_algum(
        p, ("nao esta definida", "nao definida", "ausente", "faltando", "sem transicao", "incompleto")
    ):
        return _resultado_de_conceito(CONCEITOS_FORMAIS["afd_transicao_ausente"])

    # 6. Determinismo: pedido simples/iniciante vs causal/conceitual
    fala_determinismo = _contem_algum(
        p,
        (
            "determinismo",
            "deterministico",
            "um proximo estado",
            "unico proximo estado",
            "exatamente um",
            "apenas um proximo estado",
        ),
    )
    pede_simples = _contem_algum(
        p, ("simples", "iniciante", "primeira vez", "leigo", "facil")
    )
    if fala_determinismo and pede_simples:
        return _resultado_de_conceito(CONCEITOS_FORMAIS["afd_determinismo_simples"])

    if fala_determinismo and _contem_algum(
        p, ("por que", "porque", "motivo", "razao", "significa", "explicar", "explique", "entendi")
    ):
        return _resultado_de_conceito(CONCEITOS_FORMAIS["afd_determinismo_porque"])

    # 7. Diferença entre estado inicial e estado final
    if "estado inicial" in p and "estado final" in p:
        return _resultado_de_conceito(CONCEITOS_FORMAIS["afd_inicial_vs_final"])

    # 8. Critério geral de aceitação de palavra (sem palavra binária literal)
    if _contem_algum(p, ("palavra", "cadeia")) and _contem_algum(
        p, ("aceita", "aceitacao", "rejeitada", "como sei", "como saber", "quando")
    ):
        return _resultado_de_conceito(CONCEITOS_FORMAIS["afd_aceitacao_palavra"])

    # 9. Funcionamento passo a passo de um AFD (sem palavra binária literal)
    if _contem_algum(p, ("passo a passo", "funcionamento")) and _contem_algum(
        p, ("afd", "automato")
    ):
        return _resultado_de_conceito(CONCEITOS_FORMAIS["afd_passo_a_passo"])

    # 10. Função de transição (δ e δ*)
    if "funcao de transicao" in p or (
        ("transicao" in p or "δ*" in p or "delta*" in p)
        and _contem_algum(p, ("o que e", "significa", "diferenca", "funcao"))
    ):
        return _resultado_de_conceito(CONCEITOS_FORMAIS["funcao_transicao"])

    # 11. Pedido explícito de exemplo de AFD
    if _contem_algum(p, ("exemplo", "exemplifique")) and _contem_algum(p, ("afd", "automato")):
        return _resultado_de_conceito(CONCEITOS_FORMAIS["afd_exemplo"])

    # 12. Cinco componentes de um AFD
    if _contem_algum(p, ("componente", "quintupla", "cinco")) and "afd" in p:
        return _resultado_de_conceito(CONCEITOS_FORMAIS["afd_componentes"])

    # 13. Definição de AFN
    if "afn" in p or "automato finito nao deterministico" in p:
        if _contem_algum(p, ("o que e", "defina", "definicao", "explique", "explicar", "significa")):
            return _resultado_de_conceito(CONCEITOS_FORMAIS["afn_definicao"])

    # 14. Definição genérica de AFD
    if "afd" in p or "automato finito deterministico" in p:
        if _contem_algum(p, ("o que e", "defina", "definicao", "explique", "explicar", "significa")):
            return _resultado_de_conceito(CONCEITOS_FORMAIS["afd_definicao"])

    return None


def _resultado_de_conceito(conceito: ConceitoFormal) -> ResultadoConsultaConhecimento:
    texto = conceito.formatar_resposta()
    return ResultadoConsultaConhecimento(
        encontrado=True,
        origem="conhecimento_formal",
        titulo=conceito.titulo,
        texto_formal=texto,
        contexto_para_llm=texto,
        termos_obrigatorios=conceito.termos_obrigatorios,
        termos_proibidos=conceito.termos_proibidos,
        termos_intencao=conceito.termos_intencao,
    )


def validar_explicacao_neural(
    texto_neural: str,
    consulta: ResultadoConsultaConhecimento,
) -> bool:
    """Verifica se a explicação do Qwen preserva a precisão formal e atende à intenção."""
    limpo = texto_neural.strip()
    if len(limpo) < 20:
        return False

    norm = normalizar_texto(limpo)
    for proibido in consulta.termos_proibidos:
        if normalizar_texto(proibido) in norm:
            return False

    # Bloqueia resíduos conhecidos de treinamento V4
    if "conteudo esperado" in norm or "autor:" in norm:
        return False

    for obrigatorio in consulta.termos_obrigatorios:
        if normalizar_texto(obrigatorio) not in norm:
            return False

    # Pertinência à intenção identificada
    if consulta.termos_intencao and not any(
        normalizar_texto(termo) in norm for termo in consulta.termos_intencao
    ):
        return False

    return True
