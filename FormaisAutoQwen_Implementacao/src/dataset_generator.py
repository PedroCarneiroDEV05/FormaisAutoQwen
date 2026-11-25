"""Gerador programático de exemplos didáticos de AFD validados pelo motor simbólico."""

from __future__ import annotations

import itertools
import random
from dataclasses import dataclass, field
from typing import Callable

from .afd_engine import AFD, validar_especificacao_afd
from .afd_models import EspecificacaoAFD, Transicao

OracleFn = Callable[[str], bool]


@dataclass(frozen=True)
class FamiliaAFD:
    """Representa uma especificação completa de AFD acompanhada de oráculo e descrição."""

    familia_id: str
    grupo_split: str
    titulo_linguagem: str
    alfabeto: tuple[str, ...]
    especificacao: EspecificacaoAFD
    significados_estados: dict[str, str]
    oracle: OracleFn
    palavras_teste: tuple[str, ...]


@dataclass
class ExemploGerado:
    """Registro interno completo antes da exportação limpa para JSONL de treinamento."""

    exemplo_id: str
    categoria: str
    grupo_split: str
    num_estados: int
    alfabeto: list[str]
    pergunta: str
    resposta: str
    assinatura_automato: str
    validado_simbolicamente: bool
    metadados: dict[str, object] = field(default_factory=dict)

    def para_jsonl_dict(self) -> dict[str, object]:
        """Converte o exemplo para o formato conversacional compatível com SFTTrainer/TRL."""
        return {
            "messages": [
                {"role": "user", "content": self.pergunta},
                {"role": "assistant", "content": self.resposta},
            ]
        }


def _verificar_afd_com_oraculo(spec: EspecificacaoAFD, oracle: OracleFn, max_len: int = 4) -> AFD:
    """Valida determinismo, completude e equivalência comportamental contra o oráculo."""
    afd = AFD.de_especificacao(spec, exigir_completude=True)
    alfabeto = sorted(afd.alfabeto)
    for tamanho in range(0, max_len + 1):
        for comb in itertools.product(alfabeto, repeat=tamanho):
            palavra = "".join(comb)
            res = afd.simular(palavra)
            esperado = oracle(palavra)
            if not res.sucesso_execucao or res.aceita != esperado:
                raise AssertionError(
                    f"Inconsistência detectada no AFD '{spec.nome}' para palavra '{palavra}': "
                    f"AFD retornou {res.aceita}, oráculo esperava {esperado}."
                )
    return afd


def _formatar_delta_blocos(afd: AFD) -> str:
    linhas = []
    for (orig, simb), dest in sorted(afd.delta.items()):
        linhas.append(f"- δ({orig}, {simb}) = {dest}")
    return "\n".join(linhas)


def _formatar_tabela_markdown(afd: AFD) -> str:
    alf = sorted(afd.alfabeto)
    cabecalho = "| Estado | " + " | ".join(alf) + " |"
    separador = "|---|" + "|".join(["---"] * len(alf)) + "|"
    linhas = [cabecalho, separador]
    for q in sorted(afd.estados):
        marcador = ""
        if q == afd.estado_inicial:
            marcador += "→"
        if q in afd.estados_finais:
            marcador += "*"
        rotulo = f"{marcador}{q}" if marcador else q
        dests = [afd.delta[(q, a)] for a in alf]
        linhas.append(f"| {rotulo} | " + " | ".join(dests) + " |")
    return "\n".join(linhas)


def _construir_familias_afd() -> list[FamiliaAFD]:
    """Constrói famílias parametrizadas e variadas (2 a 5 estados, múltiplos alfabetos)."""
    familias: list[FamiliaAFD] = []

    alfabetos_2 = [("0", "1"), ("a", "b"), ("x", "y")]
    alfabetos_3 = [("0", "1", "2"), ("a", "b", "c")]

    # 1) Termina com símbolo s (2 estados)
    for alf in alfabetos_2 + alfabetos_3:
        s = alf[-1]
        outros = [x for x in alf if x != s]
        trans = [Transicao("q0", s, "q1"), Transicao("q1", s, "q1")]
        for o in outros:
            trans.extend([Transicao("q0", o, "q0"), Transicao("q1", o, "q0")])
        spec = EspecificacaoAFD(
            estados=["q0", "q1"],
            alfabeto=list(alf),
            transicoes=trans,
            estado_inicial="q0",
            estados_finais=["q1"],
            nome=f"TerminaEm_{s}_{''.join(alf)}",
        )
        familias.append(
            FamiliaAFD(
                familia_id=f"termina_{s}_{''.join(alf)}",
                grupo_split=f"fam_termina_1simb_{''.join(alf)}_{s}",
                titulo_linguagem=f"palavras sobre {{{', '.join(alf)}}} que terminam com o símbolo '{s}'",
                alfabeto=alf,
                especificacao=spec,
                significados_estados={
                    "q0": f"nenhum símbolo foi lido ainda ou o último símbolo lido não foi '{s}'",
                    "q1": f"o último símbolo lido foi '{s}'",
                },
                oracle=lambda w, target=s: len(w) > 0 and w.endswith(target),
                palavras_teste=("", s, outros[0] + s, s + outros[0], outros[0] * 2 + s),
            )
        )

    # 2) Contém pelo menos um símbolo s (2 estados)
    for alf in alfabetos_2 + alfabetos_3:
        s = alf[0]
        outros = [x for x in alf if x != s]
        trans = [Transicao("q0", s, "q1"), Transicao("q1", s, "q1")]
        for o in outros:
            trans.extend([Transicao("q0", o, "q0"), Transicao("q1", o, "q1")])
        spec = EspecificacaoAFD(
            estados=["q0", "q1"],
            alfabeto=list(alf),
            transicoes=trans,
            estado_inicial="q0",
            estados_finais=["q1"],
            nome=f"Contem_{s}_{''.join(alf)}",
        )
        familias.append(
            FamiliaAFD(
                familia_id=f"contem_{s}_{''.join(alf)}",
                grupo_split=f"fam_contem_{''.join(alf)}_{s}",
                titulo_linguagem=f"palavras sobre {{{', '.join(alf)}}} que contêm pelo menos um símbolo '{s}'",
                alfabeto=alf,
                especificacao=spec,
                significados_estados={
                    "q0": f"ainda não apareceu nenhum '{s}' na palavra lida",
                    "q1": f"já apareceu pelo menos um '{s}' na palavra lida",
                },
                oracle=lambda w, target=s: target in w,
                palavras_teste=("", s, outros[0] * 3, outros[0] + s + outros[-1]),
            )
        )

    # 3) Não contém o símbolo s (2 estados)
    for alf in alfabetos_2:
        s = alf[1]
        o = alf[0]
        spec = EspecificacaoAFD(
            estados=["q0", "q1"],
            alfabeto=list(alf),
            transicoes=[
                Transicao("q0", o, "q0"),
                Transicao("q0", s, "q1"),
                Transicao("q1", o, "q1"),
                Transicao("q1", s, "q1"),
            ],
            estado_inicial="q0",
            estados_finais=["q0"],
            nome=f"Sem_{s}_{''.join(alf)}",
        )
        familias.append(
            FamiliaAFD(
                familia_id=f"sem_{s}_{''.join(alf)}",
                grupo_split=f"fam_sem_{''.join(alf)}_{s}",
                titulo_linguagem=f"palavras sobre {{{', '.join(alf)}}} que não contêm o símbolo '{s}'",
                alfabeto=alf,
                especificacao=spec,
                significados_estados={
                    "q0": f"nenhum símbolo '{s}' foi lido até agora (estado inicial e final)",
                    "q1": f"estado poço não final: já foi lido pelo menos um '{s}'",
                },
                oracle=lambda w, target=s: target not in w,
                palavras_teste=("", o * 3, s, o + s + o),
            )
        )

    # 4) Quantidade par / múltipla de k (2, 3 e 4 estados)
    for alf in alfabetos_2 + alfabetos_3:
        s = alf[0]
        outros = [x for x in alf if x != s]
        for modulo in (2, 3, 4):
            estados = [f"q{i}" for i in range(modulo)]
            trans = []
            for i in range(modulo):
                trans.append(Transicao(f"q{i}", s, f"q{(i + 1) % modulo}"))
                for o in outros:
                    trans.append(Transicao(f"q{i}", o, f"q{i}"))
            spec = EspecificacaoAFD(
                estados=estados,
                alfabeto=list(alf),
                transicoes=trans,
                estado_inicial="q0",
                estados_finais=["q0"],
                nome=f"Mult_{modulo}_{s}_{''.join(alf)}",
            )
            significados = {
                f"q{i}": f"a quantidade de símbolos '{s}' lidos até aqui deixa resto {i} na divisão por {modulo}"
                for i in range(modulo)
            }
            familias.append(
                FamiliaAFD(
                    familia_id=f"mult_{modulo}_{s}_{''.join(alf)}",
                    grupo_split=f"fam_mult_{modulo}_{''.join(alf)}_{s}",
                    titulo_linguagem=(
                        f"palavras sobre {{{', '.join(alf)}}} com quantidade de símbolos '{s}' múltipla de {modulo} "
                        "(incluindo zero ocorrências)"
                    ),
                    alfabeto=alf,
                    especificacao=spec,
                    significados_estados=significados,
                    oracle=lambda w, target=s, m=modulo: w.count(target) % m == 0,
                    palavras_teste=("", s * modulo, s * (modulo - 1), outros[0] + s + outros[-1] + s * (modulo - 1)),
                )
            )

    # 5) Começa com s (3 estados com estado poço)
    for alf in alfabetos_2 + alfabetos_3:
        s = alf[0]
        outros = [x for x in alf if x != s]
        trans = [Transicao("q0", s, "q1"), Transicao("q1", s, "q1"), Transicao("q_poco", s, "q_poco")]
        for o in outros:
            trans.extend([
                Transicao("q0", o, "q_poco"),
                Transicao("q1", o, "q1"),
                Transicao("q_poco", o, "q_poco"),
            ])
        spec = EspecificacaoAFD(
            estados=["q0", "q1", "q_poco"],
            alfabeto=list(alf),
            transicoes=trans,
            estado_inicial="q0",
            estados_finais=["q1"],
            nome=f"ComecaCom_{s}_{''.join(alf)}",
        )
        familias.append(
            FamiliaAFD(
                familia_id=f"comeca_{s}_{''.join(alf)}",
                grupo_split=f"fam_comeca_{''.join(alf)}_{s}",
                titulo_linguagem=f"palavras sobre {{{', '.join(alf)}}} que começam com o símbolo '{s}'",
                alfabeto=alf,
                especificacao=spec,
                significados_estados={
                    "q0": "estado inicial (nenhum símbolo lido ainda)",
                    "q1": f"a palavra começou com '{s}' (estado de aceitação)",
                    "q_poco": f"estado poço: o primeiro símbolo não foi '{s}'",
                },
                oracle=lambda w, target=s: w.startswith(target),
                palavras_teste=("", s, s + outros[0] * 2, outros[0] + s),
            )
        )

    # 6) Termina com par s0 s1 (3 estados)
    for alf in alfabetos_2:
        a, b = alf[0], alf[1]
        spec = EspecificacaoAFD(
            estados=["s0", "s1", "s2"],
            alfabeto=list(alf),
            transicoes=[
                Transicao("s0", a, "s1"),
                Transicao("s0", b, "s0"),
                Transicao("s1", a, "s1"),
                Transicao("s1", b, "s2"),
                Transicao("s2", a, "s1"),
                Transicao("s2", b, "s0"),
            ],
            estado_inicial="s0",
            estados_finais=["s2"],
            nome=f"TerminaPar_{a}{b}",
        )
        familias.append(
            FamiliaAFD(
                familia_id=f"termina_par_{a}{b}",
                grupo_split=f"fam_termina_par_{a}{b}",
                titulo_linguagem=f"palavras sobre {{{a}, {b}}} que terminam exatamente com a sequência '{a}{b}'",
                alfabeto=alf,
                especificacao=spec,
                significados_estados={
                    "s0": f"não terminou em '{a}' nem em '{a}{b}'",
                    "s1": f"o último símbolo lido foi '{a}' (prefixo parcial de '{a}{b}')",
                    "s2": f"os dois últimos símbolos lidos foram '{a}{b}' (estado final)",
                },
                oracle=lambda w, suf=a + b: w.endswith(suf),
                palavras_teste=("", a, a + b, b + a + a + b, a + b + a),
            )
        )

    # 7) Contém subpalavra ab (3 estados)
    for alf in alfabetos_2:
        a, b = alf[0], alf[1]
        spec = EspecificacaoAFD(
            estados=["q0", "q1", "q2"],
            alfabeto=list(alf),
            transicoes=[
                Transicao("q0", a, "q1"),
                Transicao("q0", b, "q0"),
                Transicao("q1", a, "q1"),
                Transicao("q1", b, "q2"),
                Transicao("q2", a, "q2"),
                Transicao("q2", b, "q2"),
            ],
            estado_inicial="q0",
            estados_finais=["q2"],
            nome=f"Subpalavra_{a}{b}",
        )
        familias.append(
            FamiliaAFD(
                familia_id=f"subpalavra_{a}{b}",
                grupo_split=f"fam_subpalavra_{a}{b}",
                titulo_linguagem=f"palavras sobre {{{a}, {b}}} que contêm '{a}{b}' como subpalavra",
                alfabeto=alf,
                especificacao=spec,
                significados_estados={
                    "q0": f"'{a}{b}' ainda não ocorreu e o último símbolo não foi '{a}'",
                    "q1": f"'{a}{b}' ainda não ocorreu, mas o último símbolo foi '{a}'",
                    "q2": f"a subpalavra '{a}{b}' já foi encontrada (permanece aceitando)",
                },
                oracle=lambda w, sub=a + b: sub in w,
                palavras_teste=("", b * 3, a + b, b + a + b + a, a * 3),
            )
        )

    # 8) Exatamente k ocorrências do símbolo s (k=1 -> 3 estados; k=2 -> 4 estados; k=3 -> 5 estados)
    for alf in alfabetos_2:
        s = alf[1]
        o = alf[0]
        for k in (1, 2, 3):
            estados = [f"q{i}" for i in range(k + 1)] + ["q_excesso"]
            trans = []
            for i in range(k + 1):
                prox = f"q{i + 1}" if i < k else "q_excesso"
                trans.append(Transicao(f"q{i}", s, prox))
                trans.append(Transicao(f"q{i}", o, f"q{i}"))
            trans.append(Transicao("q_excesso", s, "q_excesso"))
            trans.append(Transicao("q_excesso", o, "q_excesso"))
            spec = EspecificacaoAFD(
                estados=estados,
                alfabeto=list(alf),
                transicoes=trans,
                estado_inicial="q0",
                estados_finais=[f"q{k}"],
                nome=f"Exatamente_{k}_{s}_{''.join(alf)}",
            )
            significados = {f"q{i}": f"foram lidos exatamente {i} símbolo(s) '{s}'" for i in range(k + 1)}
            significados["q_excesso"] = f"estado poço: foram lidos mais de {k} símbolos '{s}'"
            familias.append(
                FamiliaAFD(
                    familia_id=f"exatamente_{k}_{s}_{''.join(alf)}",
                    grupo_split=f"fam_exat_{k}_{''.join(alf)}_{s}",
                    titulo_linguagem=f"palavras sobre {{{o}, {s}}} com exatamente {k} ocorrência(s) de '{s}'",
                    alfabeto=alf,
                    especificacao=spec,
                    significados_estados=significados,
                    oracle=lambda w, target=s, c=k: w.count(target) == c,
                    palavras_teste=("", s * k, o + s * k + o, s * (k + 1)),
                )
            )

    # 9) Começa com s e possui comprimento >= k (k=2 -> 4 estados; k=3 -> 5 estados)
    for alf in alfabetos_2:
        s, o = alf[1], alf[0]
        for k in (2, 3):
            estados = [f"q{i}" for i in range(k + 1)] + ["q_poco"]
            trans = [
                Transicao("q0", s, "q1"),
                Transicao("q0", o, "q_poco"),
            ]
            for i in range(1, k):
                trans.append(Transicao(f"q{i}", s, f"q{i + 1}"))
                trans.append(Transicao(f"q{i}", o, f"q{i + 1}"))
            trans.append(Transicao(f"q{k}", s, f"q{k}"))
            trans.append(Transicao(f"q{k}", o, f"q{k}"))
            trans.append(Transicao("q_poco", s, "q_poco"))
            trans.append(Transicao("q_poco", o, "q_poco"))
            spec = EspecificacaoAFD(
                estados=estados,
                alfabeto=list(alf),
                transicoes=trans,
                estado_inicial="q0",
                estados_finais=[f"q{k}"],
                nome=f"Comeca_{s}_CompMin_{k}_{''.join(alf)}",
            )
            significados = {
                "q0": "estado inicial (palavra vazia ainda)",
                "q_poco": f"estado poço: a palavra não começou com '{s}'",
            }
            for i in range(1, k):
                significados[f"q{i}"] = f"começou com '{s}' e tem comprimento {i} (ainda menor que {k})"
            significados[f"q{k}"] = f"começou com '{s}' e atingiu comprimento >= {k} (estado final)"
            familias.append(
                FamiliaAFD(
                    familia_id=f"comeca_{s}_min{k}_{''.join(alf)}",
                    grupo_split=f"fam_comeca_min{k}_{''.join(alf)}_{s}",
                    titulo_linguagem=f"palavras sobre {{{o}, {s}}} que começam com '{s}' e têm comprimento de pelo menos {k} símbolos",
                    alfabeto=alf,
                    especificacao=spec,
                    significados_estados=significados,
                    oracle=lambda w, target=s, min_len=k: w.startswith(target) and len(w) >= min_len,
                    palavras_teste=("", s, s * (k - 1) + o, o + s * k, s * k),
                )
            )

    # 10) Começa e termina com o mesmo símbolo (5 estados, exige palavra não vazia)
    for alf in alfabetos_2:
        a, b = alf[0], alf[1]
        spec = EspecificacaoAFD(
            estados=["q0", "q_a_ok", "q_a_no", "q_b_ok", "q_b_no"],
            alfabeto=list(alf),
            transicoes=[
                Transicao("q0", a, "q_a_ok"),
                Transicao("q0", b, "q_b_ok"),
                Transicao("q_a_ok", a, "q_a_ok"),
                Transicao("q_a_ok", b, "q_a_no"),
                Transicao("q_a_no", a, "q_a_ok"),
                Transicao("q_a_no", b, "q_a_no"),
                Transicao("q_b_ok", a, "q_b_no"),
                Transicao("q_b_ok", b, "q_b_ok"),
                Transicao("q_b_no", a, "q_b_no"),
                Transicao("q_b_no", b, "q_b_ok"),
            ],
            estado_inicial="q0",
            estados_finais=["q_a_ok", "q_b_ok"],
            nome=f"MesmoInicioFim_{a}{b}",
        )
        familias.append(
            FamiliaAFD(
                familia_id=f"mesmo_inicio_fim_{a}{b}",
                grupo_split=f"fam_mesmo_inicio_fim_{a}{b}",
                titulo_linguagem=f"palavras não vazias sobre {{{a}, {b}}} que começam e terminam com o mesmo símbolo",
                alfabeto=alf,
                especificacao=spec,
                significados_estados={
                    "q0": "estado inicial (nenhum símbolo lido; ε é rejeitada)",
                    "q_a_ok": f"começou com '{a}' e o último símbolo também foi '{a}' (final)",
                    "q_a_no": f"começou com '{a}', mas o último símbolo foi '{b}'",
                    "q_b_ok": f"começou com '{b}' e o último símbolo também foi '{b}' (final)",
                    "q_b_no": f"começou com '{b}', mas o último símbolo foi '{a}'",
                },
                oracle=lambda w: len(w) >= 1 and w[0] == w[-1],
                palavras_teste=("", a, a + b + a, a + b, b + a + b),
            )
        )

    # 11) Binário múltiplo de 3 (3 estados, {0,1}, aceita ε como 0)
    spec_div3 = EspecificacaoAFD(
        estados=["r0", "r1", "r2"],
        alfabeto=["0", "1"],
        transicoes=[
            Transicao("r0", "0", "r0"),
            Transicao("r0", "1", "r1"),
            Transicao("r1", "0", "r2"),
            Transicao("r1", "1", "r0"),
            Transicao("r2", "0", "r1"),
            Transicao("r2", "1", "r2"),
        ],
        estado_inicial="r0",
        estados_finais=["r0"],
        nome="BinarioDiv3",
    )
    familias.append(
        FamiliaAFD(
            familia_id="binario_div3",
            grupo_split="fam_binario_div3",
            titulo_linguagem="palavras binárias cujo valor em base 2 é divisível por 3 (considerando ε com valor 0)",
            alfabeto=("0", "1"),
            especificacao=spec_div3,
            significados_estados={
                "r0": "o número binário lido até agora deixa resto 0 na divisão por 3 (final)",
                "r1": "o número binário lido até agora deixa resto 1 na divisão por 3",
                "r2": "o número binário lido até agora deixa resto 2 na divisão por 3",
            },
            oracle=lambda w: (0 if w == "" else int(w, 2)) % 3 == 0,
            palavras_teste=("", "0", "11", "110", "101", "1001"),
        )
    )

    return familias


def _gerar_fundamentos(familias_validadas: list[tuple[FamiliaAFD, AFD]]) -> list[ExemploGerado]:
    """Gera exemplos didáticos de fundamentos de AFD com exemplos concretos validados."""
    exemplos: list[ExemploGerado] = []
    # Usa duas famílias com alfabetos distintos apenas para ilustrar definições sem colidir com grupos de treino/teste
    especs_fundamentos = [
        (
            "fund_definicao_afd",
            "O que é um Autômato Finito Determinístico (AFD) e como ele decide a aceitação de uma palavra?",
            (
                "Um Autômato Finito Determinístico (AFD) é um modelo matemático de computação que reconhece "
                "linguagens regulares. Ele lê uma palavra símbolo por símbolo, da esquerda para a direita, "
                "partindo de um estado inicial único e mudando de estado de forma totalmente determinada.\n\n"
                "Formalmente, é definido pela quíntupla M = (Q, Σ, δ, q0, F). Após consumir todos os símbolos "
                "da entrada, a palavra é aceita se, e somente se, o estado alcançado pertencer ao conjunto F "
                "de estados finais; caso contrário, é rejeitada."
            ),
        ),
        (
            "fund_quintupla",
            "Quais são os cinco elementos da quíntupla formal M = (Q, Σ, δ, q0, F) de um AFD?",
            (
                "Os cinco componentes formais de um AFD M = (Q, Σ, δ, q0, F) são:\n"
                "- Q: conjunto finito e não vazio de estados;\n"
                "- Σ: alfabeto finito de símbolos de entrada;\n"
                "- δ: função de transição total δ: Q × Σ → Q, que determina o próximo estado;\n"
                "- q0: estado inicial único pertencente a Q;\n"
                "- F: subconjunto de Q formado pelos estados finais (ou de aceitação)."
            ),
        ),
        (
            "fund_determinismo",
            "O que garante o determinismo em um AFD? Quando essa propriedade é violada?",
            (
                "O determinismo significa que, a partir de qualquer estado q ∈ Q e para qualquer símbolo a ∈ Σ, "
                "existe no máximo um (e em AFDs completos, exatamente um) estado de destino δ(q, a).\n\n"
                "Essa propriedade é violada em duas situações principais:\n"
                "1. Quando o mesmo par (estado, símbolo) aponta para dois ou mais estados distintos;\n"
                "2. Quando existem transições espontâneas/vazias (transições ε) sem consumo de símbolo."
            ),
        ),
        (
            "fund_completude_poco",
            "Qual é a diferença entre um AFD completo e um autômato com transições ausentes? Como o estado poço resolve isso?",
            (
                "Em um AFD completo, a função de transição δ: Q × Σ → Q deve estar definida para todos os pares "
                "(q, a) ∈ Q × Σ. Se algum par não possuir transição definida, a especificação está incompleta.\n\n"
                "Para completar o autômato sem alterar a linguagem aceita, cria-se um estado poço não final "
                "(por exemplo, q_poco ∉ F): todas as transições ausentes passam a apontar para q_poco, e para "
                "todo símbolo a ∈ Σ define-se δ(q_poco, a) = q_poco."
            ),
        ),
        (
            "fund_palavra_vazia",
            "Como um AFD processa a palavra vazia ε? Ela é sempre rejeitada?",
            (
                "Não. Como a palavra vazia ε não possui símbolos, nenhuma transição é executada e o autômato "
                "permanece no estado inicial q0.\n\n"
                "Portanto, ε é aceita se, e somente se, q0 ∈ F. Se q0 não pertencer ao conjunto de estados "
                "finais F, a palavra vazia é rejeitada."
            ),
        ),
        (
            "fund_delta_vs_f",
            "Qual é o papel da função de transição δ em comparação com o conjunto de estados finais F?",
            (
                "A função de transição δ governa a navegação entre estados durante a leitura de cada símbolo "
                "da palavra, respondendo 'para qual estado o autômato vai?'.\n\n"
                "Já o conjunto F atua apenas após o término da leitura da palavra inteira, decidindo a aceitação: "
                "se o estado final alcançado estiver em F, a palavra é aceita; caso contrário, é rejeitada."
            ),
        ),
        (
            "fund_afd_vs_afn",
            "Qual é a diferença fundamental entre um AFD e um Autômato Finito Não Determinístico (AFN)?",
            (
                "No AFD, para cada estado e símbolo do alfabeto há exatamente um próximo estado definido e não "
                "há transições ε. No AFN, um par (estado, símbolo) pode levar a zero, um ou vários estados "
                "simultaneamente, além de poder usar transições ε.\n\n"
                "Em termos de poder computacional, ambos reconhecem exatamente a mesma classe de linguagens: "
                "as linguagens regulares."
            ),
        ),
        (
            "fund_inalcancaveis",
            "O que são estados inalcançáveis em um AFD e por que vale a pena detectá-los?",
            (
                "Um estado q ∈ Q é inalcançável quando não existe nenhuma palavra em Σ* capaz de levar o autômato "
                "do estado inicial q0 até q por meio da função δ.\n\n"
                "Embora estados inalcançáveis não violem a definição formal de AFD, sua presença indica excesso "
                "estrutural ou erro de modelagem, podendo ser removidos sem modificar a linguagem reconhecida."
            ),
        ),
    ]

    for idx, (fid, pergunta, resposta) in enumerate(especs_fundamentos, start=1):
        exemplos.append(
            ExemploGerado(
                exemplo_id=f"fund_{idx:03d}",
                categoria="fundamentos",
                grupo_split=f"fund_{fid}",
                num_estados=0,
                alfabeto=[],
                pergunta=pergunta,
                resposta=resposta,
                assinatura_automato=f"conceitual:{fid}",
                validado_simbolicamente=True,
                metadados={"topico": fid},
            )
        )

    # Adiciona fundamentos exemplificados com AFDs reais validados pelo motor
    for idx, (fam, afd) in enumerate(familias_validadas[:4], start=1):
        palavras_ok = [p for p in fam.palavras_teste if afd.simular(p).aceita]
        palavras_nok = [p for p in fam.palavras_teste if not afd.simular(p).aceita]
        ex_ok = palavras_ok[0] if palavras_ok else fam.palavras_teste[0]
        ex_nok = palavras_nok[0] if palavras_nok else fam.palavras_teste[-1]
        sim_ok = afd.simular(ex_ok)
        sim_nok = afd.simular(ex_nok)
        pergunta = (
            f"Explique como funcionam estado inicial, função de transição e estados finais usando "
            f"um AFD concreto sobre {{{', '.join(fam.alfabeto)}}} que reconhece {fam.titulo_linguagem}."
        )
        resposta = (
            f"Podemos ilustrar os componentes com um AFD completo de {len(afd.estados)} estados "
            f"que reconhece {fam.titulo_linguagem}:\n\n"
            f"{afd.formatar_definicao_formal()}\n\n"
            f"- O estado inicial {afd.estado_inicial} marca o ponto de partida antes de ler qualquer símbolo.\n"
            f"- A função δ define exatamente 1 destino para cada um dos {len(afd.estados) * len(afd.alfabeto)} "
            f"pares em Q × Σ.\n"
            f"- O conjunto F = {{{', '.join(afd.listar_estados_finais())}}} determina quais estados aceitam ao fim da leitura.\n\n"
            f"Exemplo de aceitação:\n{sim_ok.explicacao_didatica()}\n\n"
            f"Exemplo de rejeição:\n{sim_nok.explicacao_didatica()}"
        )
        exemplos.append(
            ExemploGerado(
                exemplo_id=f"fund_ex_{idx:03d}",
                categoria="fundamentos",
                grupo_split=fam.grupo_split,
                num_estados=len(afd.estados),
                alfabeto=list(fam.alfabeto),
                pergunta=pergunta,
                resposta=resposta,
                assinatura_automato=fam.familia_id,
                validado_simbolicamente=True,
                metadados={"familia_id": fam.familia_id},
            )
        )

    return exemplos


def _gerar_interpretacao(fam: FamiliaAFD, afd: AFD) -> list[ExemploGerado]:
    """Gera exemplos de interpretação formal a partir da quíntupla e tabela de transições."""
    exemplos: list[ExemploGerado] = []
    tabela = _formatar_tabela_markdown(afd)
    aceita_vazia = afd.simular("").aceita
    exemplos_ok = [p if p != "" else "ε" for p in fam.palavras_teste if afd.simular(p).aceita][:2]
    exemplos_nok = [p if p != "" else "ε" for p in fam.palavras_teste if not afd.simular(p).aceita][:2]

    significados_fmt = "\n".join(
        f"- {est}: {desc}" for est, desc in fam.significados_estados.items()
    )

    pergunta_1 = (
        f"Considere o AFD M = (Q, Σ, δ, q0, F) com Q = {{{', '.join(sorted(afd.estados))}}}, "
        f"Σ = {{{', '.join(sorted(afd.alfabeto))}}}, estado inicial {afd.estado_inicial}, "
        f"F = {{{', '.join(afd.listar_estados_finais())}}} e tabela de transições:\n\n"
        f"{tabela}\n\n"
        "Interprete o papel dos estados, informe se a palavra vazia ε é aceita e descreva a linguagem reconhecida."
    )
    resposta_1 = (
        f"Analisando a quíntupla de {len(afd.estados)} estados:\n\n"
        f"**Significado dos estados:**\n{significados_fmt}\n\n"
        f"**Palavra vazia ε:** Como o estado inicial é {afd.estado_inicial} e "
        f"F = {{{', '.join(afd.listar_estados_finais())}}}, a palavra vazia ε é "
        f"{'aceita (pois q0 ∈ F)' if aceita_vazia else 'rejeitada (pois q0 ∉ F)'}.\n\n"
        f"**Linguagem reconhecida:** O autômato reconhece {fam.titulo_linguagem}.\n"
        f"- Exemplos aceitos: {', '.join(exemplos_ok) if exemplos_ok else 'nenhum no conjunto de teste'}\n"
        f"- Exemplos rejeitados: {', '.join(exemplos_nok) if exemplos_nok else 'nenhum no conjunto de teste'}"
    )
    exemplos.append(
        ExemploGerado(
            exemplo_id=f"interp_{fam.familia_id}_1",
            categoria="interpretacao",
            grupo_split=fam.grupo_split,
            num_estados=len(afd.estados),
            alfabeto=list(fam.alfabeto),
            pergunta=pergunta_1,
            resposta=resposta_1,
            assinatura_automato=fam.familia_id,
            validado_simbolicamente=True,
            metadados={"familia_id": fam.familia_id},
        )
    )

    # Segunda variação: foco em propriedades estruturais e aceitação de ε
    pergunta_2 = (
        f"Dado o AFD abaixo:\n{afd.formatar_definicao_formal()}\n\n"
        "Verifique se o autômato é completo, identifique os estados finais e informe quais estados são alcançáveis."
    )
    val = afd.validacao
    resposta_2 = (
        f"Análise estrutural do AFD:\n"
        f"- Total de estados: {len(afd.estados)} ({', '.join(sorted(afd.estados))}).\n"
        f"- Alfabeto: Σ = {{{', '.join(sorted(afd.alfabeto))}}}.\n"
        f"- Estado inicial: {afd.estado_inicial}.\n"
        f"- Estados finais: F = {{{', '.join(val.estados_finais_validos)}}}.\n"
        f"- Completude: {'Completo' if val.completo else 'Incompleto'}, pois todas as "
        f"{len(afd.estados) * len(afd.alfabeto)} combinações em Q × Σ possuem exatamente um destino definido.\n"
        f"- Estados inalcançáveis: {'nenhum (todos os estados são alcançáveis a partir de ' + afd.estado_inicial + ')' if not val.estados_inalcancaveis else ', '.join(val.estados_inalcancaveis)}."
    )
    exemplos.append(
        ExemploGerado(
            exemplo_id=f"interp_{fam.familia_id}_2",
            categoria="interpretacao",
            grupo_split=fam.grupo_split,
            num_estados=len(afd.estados),
            alfabeto=list(fam.alfabeto),
            pergunta=pergunta_2,
            resposta=resposta_2,
            assinatura_automato=fam.familia_id,
            validado_simbolicamente=True,
            metadados={"familia_id": fam.familia_id},
        )
    )

    return exemplos


def _gerar_construcao(fam: FamiliaAFD, afd: AFD) -> list[ExemploGerado]:
    """Gera exemplos de construção formal de AFDs completos."""
    significados_fmt = "\n".join(
        f"- {est}: {desc}" for est, desc in fam.significados_estados.items()
    )
    aceita_list = [p for p in fam.palavras_teste if afd.simular(p).aceita]
    rejeita_list = [p for p in fam.palavras_teste if not afd.simular(p).aceita]

    p_aceita = aceita_list[0] if aceita_list else fam.palavras_teste[0]
    p_rejeita = rejeita_list[0] if rejeita_list else fam.palavras_teste[-1]
    sim_a = afd.simular(p_aceita)
    sim_r = afd.simular(p_rejeita)

    pergunta = (
        f"Construa um AFD completo sobre o alfabeto {{{', '.join(fam.alfabeto)}}} que reconheça "
        f"{fam.titulo_linguagem}. Apresente a quíntupla formal M = (Q, Σ, δ, q0, F), o significado "
        "dos estados, todas as transições e teste uma palavra aceita e uma rejeitada."
    )
    resposta = (
        f"Para reconhecer {fam.titulo_linguagem}, utilizamos um AFD completo com {len(afd.estados)} estados:\n\n"
        f"**Significado dos estados:**\n{significados_fmt}\n\n"
        f"**Definição formal:**\n"
        f"- Q = {{{', '.join(sorted(afd.estados))}}}\n"
        f"- Σ = {{{', '.join(sorted(afd.alfabeto))}}}\n"
        f"- q0 = {afd.estado_inicial}\n"
        f"- F = {{{', '.join(afd.listar_estados_finais())}}}\n\n"
        f"**Função de transição δ:**\n{_formatar_delta_blocos(afd)}\n\n"
        f"**Verificação prática:**\n"
        f"1) {sim_a.explicacao_didatica()}\n\n"
        f"2) {sim_r.explicacao_didatica()}"
    )

    pergunta_tabela = (
        f"Monte a tabela de transições de um AFD completo sobre Σ = {{{', '.join(fam.alfabeto)}}} "
        f"para reconhecer {fam.titulo_linguagem}, destacando estado inicial e estados finais."
    )
    resposta_tabela = (
        f"Utilizando {len(afd.estados)} estados com estado inicial {afd.estado_inicial} e "
        f"estados finais F = {{{', '.join(afd.listar_estados_finais())}}}:\n\n"
        f"{_formatar_tabela_markdown(afd)}\n\n"
        f"(Legenda: '→' indica estado inicial; '*' indica estado final.)\n\n"
        f"**Significado dos estados:**\n{significados_fmt}"
    )

    return [
        ExemploGerado(
            exemplo_id=f"constr_{fam.familia_id}_1",
            categoria="construcao",
            grupo_split=fam.grupo_split,
            num_estados=len(afd.estados),
            alfabeto=list(fam.alfabeto),
            pergunta=pergunta,
            resposta=resposta,
            assinatura_automato=fam.familia_id,
            validado_simbolicamente=True,
            metadados={"familia_id": fam.familia_id},
        ),
        ExemploGerado(
            exemplo_id=f"constr_{fam.familia_id}_2",
            categoria="construcao",
            grupo_split=fam.grupo_split,
            num_estados=len(afd.estados),
            alfabeto=list(fam.alfabeto),
            pergunta=pergunta_tabela,
            resposta=resposta_tabela,
            assinatura_automato=fam.familia_id,
            validado_simbolicamente=True,
            metadados={"familia_id": fam.familia_id},
        ),
    ]


def _gerar_simulacao(fam: FamiliaAFD, afd: AFD) -> list[ExemploGerado]:
    """Gera exemplos de simulação passo a passo diretamente da saída do motor simbólico."""
    exemplos: list[ExemploGerado] = []
    definicao = afd.formatar_definicao_formal()

    for idx, palavra in enumerate(fam.palavras_teste[:3], start=1):
        sim = afd.simular(palavra)
        exib = "ε (palavra vazia)" if sim.palavra_normalizada == "" else f"'{sim.palavra_normalizada}'"
        pergunta = (
            f"Considere o AFD abaixo:\n{definicao}\n\n"
            f"Simule a leitura da palavra {exib}, mostrando cada transição executada, o estado final "
            "alcançado e se a palavra é aceita ou rejeitada."
        )
        resposta = sim.explicacao_didatica()
        exemplos.append(
            ExemploGerado(
                exemplo_id=f"sim_{fam.familia_id}_{idx}",
                categoria="simulacao",
                grupo_split=fam.grupo_split,
                num_estados=len(afd.estados),
                alfabeto=list(fam.alfabeto),
                pergunta=pergunta,
                resposta=resposta,
                assinatura_automato=fam.familia_id,
                validado_simbolicamente=True,
                metadados={"familia_id": fam.familia_id, "palavra": sim.palavra_normalizada, "aceita": sim.aceita},
            )
        )

    # Simulação comparada de duas palavras juntas
    if len(fam.palavras_teste) >= 4:
        w1, w2 = fam.palavras_teste[1], fam.palavras_teste[3]
        s1, s2 = afd.simular(w1), afd.simular(w2)
        pergunta_dupla = (
            f"Dado o AFD:\n{definicao}\n\n"
            f"Processe as palavras '{w1}' e '{w2}', mostrando os estados visitados e a decisão final de cada uma."
        )
        resposta_dupla = f"{s1.explicacao_didatica()}\n\n{s2.explicacao_didatica()}"
        exemplos.append(
            ExemploGerado(
                exemplo_id=f"sim_{fam.familia_id}_dupla",
                categoria="simulacao",
                grupo_split=fam.grupo_split,
                num_estados=len(afd.estados),
                alfabeto=list(fam.alfabeto),
                pergunta=pergunta_dupla,
                resposta=resposta_dupla,
                assinatura_automato=fam.familia_id,
                validado_simbolicamente=True,
                metadados={"familia_id": fam.familia_id, "palavras": [w1, w2]},
            )
        )

    return exemplos


def _gerar_analise_erros(fam: FamiliaAFD, afd: AFD) -> list[ExemploGerado]:
    """Injeta defeitos estruturais reais e gera diagnósticos validados pelo motor simbólico."""
    exemplos: list[ExemploGerado] = []
    estados_ord = sorted(afd.estados)
    alf_ord = sorted(afd.alfabeto)
    q_alvo = estados_ord[0]
    q_alt = estados_ord[-1]
    s_alvo = alf_ord[0]

    def _formatar_spec_bruta(spec: EspecificacaoAFD) -> str:
        linhas = [
            f"- Q = {{{', '.join(spec.estados)}}}",
            f"- Σ = {{{', '.join(spec.alfabeto)}}}",
            f"- q0 = {spec.estado_inicial}",
            f"- F = {{{', '.join(spec.estados_finais)}}}",
            "- Transições informadas:",
        ]
        for t in spec.transicoes:
            linhas.append(f"  δ({t.origem}, {t.simbolo}) = {t.destino}")
        return "\n".join(linhas)

    # Erro 1: Não determinismo (dois destinos distintos para o mesmo (q, a))
    trans_nd = list(fam.especificacao.transicoes)
    destino_atual = afd.delta[(q_alvo, s_alvo)]
    destino_conflitante = next(q for q in estados_ord if q != destino_atual)
    trans_nd.append(Transicao(q_alvo, s_alvo, destino_conflitante))
    spec_nd = EspecificacaoAFD(
        estados=list(fam.especificacao.estados),
        alfabeto=list(fam.especificacao.alfabeto),
        transicoes=trans_nd,
        estado_inicial=fam.especificacao.estado_inicial,
        estados_finais=list(fam.especificacao.estados_finais),
        nome=f"{fam.familia_id}_erro_nd",
    )
    val_nd = validar_especificacao_afd(spec_nd)
    assert not val_nd.deterministico and not val_nd.valido_como_afd
    exemplos.append(
        ExemploGerado(
            exemplo_id=f"erro_{fam.familia_id}_nd",
            categoria="analise_erros",
            grupo_split=fam.grupo_split,
            num_estados=len(spec_nd.estados),
            alfabeto=list(fam.alfabeto),
            pergunta=(
                "Analise a especificação abaixo e diga se ela define um AFD válido. "
                "Identifique precisamente qualquer erro estrutural:\n\n"
                f"{_formatar_spec_bruta(spec_nd)}"
            ),
            resposta=(
                f"{val_nd.resumo_didatico()}\n\n"
                f"Correção sugerida: manter apenas uma transição para o par ({q_alvo}, '{s_alvo}'), "
                "removendo a ambiguidade não determinística."
            ),
            assinatura_automato=f"{fam.familia_id}:nd",
            validado_simbolicamente=True,
            metadados={"tipo_erro": "NAO_DETERMINISMO"},
        )
    )

    # Erro 2: Incompletude (transições removidas)
    removidas = {(q_alvo, s_alvo)}
    if len(estados_ord) >= 2 and len(alf_ord) >= 2:
        removidas.add((q_alt, alf_ord[1]))
    trans_inc = [t for t in fam.especificacao.transicoes if (t.origem, t.simbolo) not in removidas]
    spec_inc = EspecificacaoAFD(
        estados=list(fam.especificacao.estados),
        alfabeto=list(fam.especificacao.alfabeto),
        transicoes=trans_inc,
        estado_inicial=fam.especificacao.estado_inicial,
        estados_finais=list(fam.especificacao.estados_finais),
        nome=f"{fam.familia_id}_erro_incompleto",
    )
    val_inc = validar_especificacao_afd(spec_inc)
    assert val_inc.deterministico and not val_inc.completo
    afd_inc = AFD.de_especificacao(spec_inc, exigir_completude=False)
    afd_corrigido = afd_inc.completar_com_estado_poco()
    exemplos.append(
        ExemploGerado(
            exemplo_id=f"erro_{fam.familia_id}_inc",
            categoria="analise_erros",
            grupo_split=fam.grupo_split,
            num_estados=len(spec_inc.estados),
            alfabeto=list(fam.alfabeto),
            pergunta=(
                "A especificação a seguir forma um AFD completo? Se não, liste exatamente as "
                "transições ausentes e mostre como completá-la:\n\n"
                f"{_formatar_spec_bruta(spec_inc)}"
            ),
            resposta=(
                f"{val_inc.resumo_didatico()}\n\n"
                "Para tornar o AFD completo sem alterar a linguagem aceita, adicionamos o estado poço "
                f"não final 'q_poco' e direcionamos para ele todas as transições ausentes:\n"
                f"{afd_corrigido.formatar_definicao_formal()}"
            ),
            assinatura_automato=f"{fam.familia_id}:incompleto",
            validado_simbolicamente=True,
            metadados={"tipo_erro": "AFD_INCOMPLETO"},
        )
    )

    # Erro 3: Variação entre transição ε, estado final inválido ou símbolo fora de Σ
    variante = len(estados_ord) % 3
    if variante == 0:
        spec_def = EspecificacaoAFD(
            estados=list(fam.especificacao.estados),
            alfabeto=list(fam.especificacao.alfabeto),
            transicoes=list(fam.especificacao.transicoes) + [Transicao(q_alvo, "ε", q_alt)],
            estado_inicial=fam.especificacao.estado_inicial,
            estados_finais=list(fam.especificacao.estados_finais),
        )
        tipo_erro = "TRANSICAO_EPSILON"
    elif variante == 1:
        spec_def = EspecificacaoAFD(
            estados=list(fam.especificacao.estados),
            alfabeto=list(fam.especificacao.alfabeto),
            transicoes=list(fam.especificacao.transicoes),
            estado_inicial=fam.especificacao.estado_inicial,
            estados_finais=list(fam.especificacao.estados_finais) + ["q_inexistente"],
        )
        tipo_erro = "ESTADO_FINAL_FORA_DE_Q"
    else:
        simbolo_extra = "z" if "z" not in fam.alfabeto else "9"
        spec_def = EspecificacaoAFD(
            estados=list(fam.especificacao.estados),
            alfabeto=list(fam.especificacao.alfabeto),
            transicoes=list(fam.especificacao.transicoes) + [Transicao(q_alvo, simbolo_extra, q_alt)],
            estado_inicial=fam.especificacao.estado_inicial,
            estados_finais=list(fam.especificacao.estados_finais),
        )
        tipo_erro = "TRANSICAO_SIMBOLO_FORA_DE_SIGMA"

    val_def = validar_especificacao_afd(spec_def)
    assert not val_def.valido_como_afd
    exemplos.append(
        ExemploGerado(
            exemplo_id=f"erro_{fam.familia_id}_{tipo_erro.lower()}",
            categoria="analise_erros",
            grupo_split=fam.grupo_split,
            num_estados=len(spec_def.estados),
            alfabeto=list(fam.alfabeto),
            pergunta=(
                "Verifique se há algum erro formal na definição de AFD abaixo e explique o motivo:\n\n"
                f"{_formatar_spec_bruta(spec_def)}"
            ),
            resposta=val_def.resumo_didatico(),
            assinatura_automato=f"{fam.familia_id}:{tipo_erro}",
            validado_simbolicamente=True,
            metadados={"tipo_erro": tipo_erro},
        )
    )

    return exemplos


def _gerar_validacao(fam: FamiliaAFD, afd: AFD) -> list[ExemploGerado]:
    """Gera exemplos de validação de AFD candidato frente a uma linguagem-alvo."""
    exemplos: list[ExemploGerado] = []

    # Caso positivo: candidato válido e equivalente ao oráculo
    pergunta_ok = (
        f"Um estudante propôs o AFD abaixo para reconhecer {fam.titulo_linguagem}:\n\n"
        f"{afd.formatar_definicao_formal()}\n\n"
        "Valide se o autômato é estruturalmente um AFD completo e se atende corretamente à linguagem pedida."
    )
    amostras_ok = [p for p in fam.palavras_teste if afd.simular(p).aceita][:2]
    amostras_nok = [p for p in fam.palavras_teste if not afd.simular(p).aceita][:2]
    resposta_ok = (
        f"{afd.validacao.resumo_didatico()}\n\n"
        f"Validação semântica: o autômato reconhece corretamente {fam.titulo_linguagem}.\n"
        f"- Palavras aceitas verificadas: {', '.join(w if w else 'ε' for w in amostras_ok) or 'nenhuma'}\n"
        f"- Palavras rejeitadas verificadas: {', '.join(w if w else 'ε' for w in amostras_nok) or 'nenhuma'}"
    )
    exemplos.append(
        ExemploGerado(
            exemplo_id=f"val_{fam.familia_id}_correto",
            categoria="validacao",
            grupo_split=fam.grupo_split,
            num_estados=len(afd.estados),
            alfabeto=list(fam.alfabeto),
            pergunta=pergunta_ok,
            resposta=resposta_ok,
            assinatura_automato=f"{fam.familia_id}:val_ok",
            validado_simbolicamente=True,
            metadados={"candidato_correto": True},
        )
    )

    # Caso negativo: candidato estruturalmente válido como AFD, mas com F errado (contraexemplo real!)
    finais_errados = sorted(afd.estados - afd.estados_finais)
    if finais_errados:
        spec_errada = EspecificacaoAFD(
            estados=list(fam.especificacao.estados),
            alfabeto=list(fam.especificacao.alfabeto),
            transicoes=list(fam.especificacao.transicoes),
            estado_inicial=fam.especificacao.estado_inicial,
            estados_finais=finais_errados[:1],
            nome=f"{fam.familia_id}_candidato_errado",
        )
        afd_errado = AFD.de_especificacao(spec_errada, exigir_completude=True)

        contraexemplo: str | None = None
        for tamanho in range(0, 5):
            for comb in itertools.product(sorted(afd.alfabeto), repeat=tamanho):
                w = "".join(comb)
                if afd_errado.simular(w).aceita != fam.oracle(w):
                    contraexemplo = w
                    break
            if contraexemplo is not None:
                break

        if contraexemplo is not None:
            sim_errado = afd_errado.simular(contraexemplo)
            esperado_str = "ACEITA" if fam.oracle(contraexemplo) else "REJEITADA"
            obtido_str = "ACEITA" if sim_errado.aceita else "REJEITADA"
            exib_w = "ε (palavra vazia)" if contraexemplo == "" else f"'{contraexemplo}'"

            pergunta_nok = (
                f"Um estudante apresentou o AFD abaixo afirmando que ele reconhece {fam.titulo_linguagem}:\n\n"
                f"{afd_errado.formatar_definicao_formal()}\n\n"
                "Valide se esse autômato é um AFD completo e se reconhece a linguagem correta. "
                "Se houver falha, apresente um contraexemplo."
            )
            resposta_nok = (
                "Estruturalmente, a especificação é um AFD determinístico e completo, porém **não reconhece "
                f"a linguagem solicitada** (o conjunto de estados finais F = {{{', '.join(afd_errado.listar_estados_finais())}}} "
                "não corresponde aos estados de aceitação esperados).\n\n"
                f"**Contraexemplo verificado:** a palavra {exib_w} deveria ser {esperado_str}, "
                f"mas é {obtido_str} pelo autômato proposto:\n"
                f"{sim_errado.explicacao_didatica()}"
            )
            exemplos.append(
                ExemploGerado(
                    exemplo_id=f"val_{fam.familia_id}_errado",
                    categoria="validacao",
                    grupo_split=fam.grupo_split,
                    num_estados=len(afd_errado.estados),
                    alfabeto=list(fam.alfabeto),
                    pergunta=pergunta_nok,
                    resposta=resposta_nok,
                    assinatura_automato=f"{fam.familia_id}:val_err",
                    validado_simbolicamente=True,
                    metadados={"candidato_correto": False, "contraexemplo": contraexemplo},
                )
            )

    return exemplos


def gerar_dataset_v3_completo(seed: int = 42) -> list[ExemploGerado]:
    """Gera e valida simbolicamente todos os exemplos das 6 categorias para a V3."""
    _ = random.Random(seed)
    familias = _construir_familias_afd()
    familias_validadas: list[tuple[FamiliaAFD, AFD]] = []

    for fam in familias:
        afd = _verificar_afd_com_oraculo(fam.especificacao, fam.oracle, max_len=4)
        familias_validadas.append((fam, afd))

    todos: list[ExemploGerado] = []
    todos.extend(_gerar_fundamentos(familias_validadas))

    for fam, afd in familias_validadas:
        todos.extend(_gerar_interpretacao(fam, afd))
        todos.extend(_gerar_construcao(fam, afd))
        todos.extend(_gerar_simulacao(fam, afd))
        todos.extend(_gerar_analise_erros(fam, afd))
        todos.extend(_gerar_validacao(fam, afd))

    return todos
