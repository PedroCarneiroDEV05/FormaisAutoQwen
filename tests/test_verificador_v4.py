"""Testes automatizados da Fase 1 do FormaisAutoQwen V4.

Executar com:
    python -B -m unittest discover -s tests -p "test_verificador_v4.py" -v
"""

from __future__ import annotations

import sys
import unittest
from pathlib import Path
from unittest import mock

RAIZ = Path(__file__).resolve().parent.parent
if str(RAIZ) not in sys.path:
    sys.path.insert(0, str(RAIZ))

from src.verificadores_v4.equivalence import afds_equivalentes  # noqa: E402
from src.verificadores_v4.model import AFDCanonico, ErroRepresentacao  # noqa: E402
from src.verificadores_v4.schema import (  # noqa: E402
    carregar_schema,
    validar_documento,
    validar_schema_json,
)
from src.verificadores_v4.simulator import (  # noqa: E402
    buscar_menor_nao_vazia,
    enumerar_shortlex,
    planejar_simulacoes,
)
from src.verificadores_v4.transformations import (  # noqa: E402
    verificar_t1,
    verificar_t2a,
    verificar_t2b,
    verificar_t3,
    verificar_t4,
)
from src.verificadores_v4.validator import validar_estrutura  # noqa: E402


def doc(
    *,
    kind: str = "afd_valid",
    convention: str = "total",
    Q: tuple[str, ...] = ("q0",),
    Sigma: tuple[str, ...] = ("a",),
    Q0: tuple[str, ...] = ("q0",),
    F: tuple[str, ...] = (),
    delta: tuple[tuple[str, str, str], ...] = (),
    epsilon: tuple[tuple[str, str], ...] = (),
    claimed_count: int | None = None,
) -> dict:
    resultado: dict = {
        "schema_version": "afd-v4-1",
        "spec_id": "TESTE",
        "kind": kind,
        "convention": convention,
        "Q": list(Q),
        "Sigma": list(Sigma),
        "Q0": list(Q0),
        "F": list(F),
        "delta": [
            {"from": origem, "symbol": simbolo, "to": destino}
            for origem, simbolo, destino in delta
        ],
        "epsilon_transitions": [
            {"from": origem, "to": destino} for origem, destino in epsilon
        ],
        "claimed_language": None,
    }
    if claimed_count is not None:
        resultado["claimed_transition_count"] = claimed_count
    return resultado


def afd_termina_com_1() -> AFDCanonico:
    return AFDCanonico.from_documento(
        doc(
            Q=("q0", "q1"),
            Sigma=("0", "1"),
            Q0=("q0",),
            F=("q1",),
            delta=(("q0", "0", "q0"), ("q0", "1", "q1"),
                   ("q1", "0", "q0"), ("q1", "1", "q1")),
            claimed_count=4,
        )
    )


def afd_ab_sigma_estrelas() -> AFDCanonico:
    return AFDCanonico.from_documento(
        doc(
            kind="afd_partial",
            convention="partial_implicit_sink",
            Q=("q0", "q1", "q2"),
            Sigma=("a", "b"),
            Q0=("q0",),
            F=("q2",),
            delta=(("q0", "a", "q1"), ("q1", "b", "q2"),
                   ("q2", "a", "q2"), ("q2", "b", "q2")),
            claimed_count=4,
        )
    )


class TestSchemaV4(unittest.TestCase):
    def test_schema_valido_total(self) -> None:
        schema = carregar_schema()
        documento = doc(
            Q=("q0", "q1"), Sigma=("0", "1"), F=("q1",),
            delta=(("q0", "0", "q1"), ("q0", "1", "q0"),
                   ("q1", "0", "q1"), ("q1", "1", "q0")),
            claimed_count=4,
        )
        self.assertEqual(validar_schema_json(documento, schema), [])
        self.assertEqual(validar_documento(documento, schema), [])

    def test_schema_valido_parcial(self) -> None:
        documento = afd_ab_sigma_estrelas().documento_original
        self.assertEqual(validar_schema_json(documento), [])
        self.assertEqual(validar_documento(documento), [])

    def test_schema_aceita_estrutura_invalida_representavel(self) -> None:
        documento = doc(
            kind="invalid_structure",
            Q=("q0", "q1"),
            Sigma=("a",),
            Q0=("q0", "q1"),
            F=("q0",),
            delta=(("q0", "a", "q0"),),
            epsilon=(("q0", "q1"),),
        )
        self.assertEqual(validar_schema_json(documento), [])

    def test_schema_rejeita_campo_ausente_e_extra(self) -> None:
        documento = doc()
        del documento["delta"]
        documento["campo_extra"] = 1
        erros = validar_schema_json(documento)
        self.assertTrue(any("delta" in erro for erro in erros))
        self.assertTrue(any("campo_extra" in erro for erro in erros))

    def test_schema_rejeita_afd_valido_com_epsilon(self) -> None:
        documento = doc(epsilon=(("q0", "q1"),))
        self.assertTrue(validar_schema_json(documento))

    def test_schema_rejeita_q_vazio_e_duplicado(self) -> None:
        self.assertTrue(validar_schema_json(doc(Q=(), Sigma=("a",))))
        self.assertTrue(validar_schema_json(doc(Q=("q0", "q0"), Sigma=("a",))))

    def test_schema_rejeita_multiplos_q0_em_afd(self) -> None:
        documento = doc(Q=("q0", "q1"), Sigma=("a",), Q0=("q0", "q1"))
        self.assertTrue(validar_schema_json(documento))

    def test_minimum_aceita_valor_igual_e_acima(self) -> None:
        for valor in (0, 1, 4):
            self.assertEqual(validar_schema_json(doc(claimed_count=valor)), [])

    def test_minimum_rejeita_valor_abaixo(self) -> None:
        erros = validar_schema_json(doc(claimed_count=-1))
        self.assertTrue(any("minimo" in erro for erro in erros))

    def test_minimum_nao_trata_bool_como_numero(self) -> None:
        for valor in (True, False):
            erros = validar_schema_json(doc(claimed_count=valor))
            self.assertTrue(any("claimed_transition_count" in erro for erro in erros))

    def test_integer_aceita_float_matematicamente_inteiro(self) -> None:
        self.assertEqual(validar_schema_json(4.0, {"type": "integer"}), [])
        self.assertEqual(validar_schema_json(-2.0, {"type": "integer"}), [])

    def test_integer_rejeita_fracao_e_booleanos(self) -> None:
        self.assertTrue(validar_schema_json(4.5, {"type": "integer"}))
        self.assertTrue(validar_schema_json(True, {"type": "integer"}))
        self.assertTrue(validar_schema_json(False, {"type": "integer"}))
        # Distincao entre number e integer.
        self.assertEqual(validar_schema_json(4.5, {"type": "number"}), [])

    def test_propriedades_relacionais_fora_do_schema(self) -> None:
        documento = doc(F=("qx",))
        self.assertEqual(validar_schema_json(documento), [])
        self.assertTrue(any("F[0]" in erro for erro in validar_documento(documento)))


class TestEstrutura(unittest.TestCase):
    def test_afd_total_valido(self) -> None:
        diagnosticos = validar_estrutura(afd_termina_com_1())
        self.assertTrue(diagnosticos.valido)

    def test_afd_parcial_valido(self) -> None:
        diagnosticos = validar_estrutura(afd_ab_sigma_estrelas())
        self.assertTrue(diagnosticos.valido)

    def test_estado_inicial_invalido(self) -> None:
        documento = doc(kind="invalid_structure", Q0=("qx",))
        self.assertIn("ESTADO_INICIAL_FORA_DE_Q", validar_estrutura(documento).codigos())

    def test_estado_final_inexistente(self) -> None:
        documento = doc(F=("qx",))
        self.assertIn("ESTADO_FINAL_FORA_DE_Q", validar_estrutura(documento).codigos())

    def test_transicao_destino_inexistente(self) -> None:
        documento = doc(kind="invalid_structure", delta=(("q0", "a", "qx"),))
        self.assertIn("TRANSICAO_DESTINO_INVALIDO", validar_estrutura(documento).codigos())

    def test_simbolo_fora_do_alfabeto(self) -> None:
        documento = doc(kind="invalid_structure", Sigma=("a",), delta=(("q0", "b", "q0"),))
        self.assertIn("SIMBOLO_FORA_DO_ALFABETO", validar_estrutura(documento).codigos())

    def test_transicao_epsilon(self) -> None:
        documento = doc(kind="invalid_structure", epsilon=(("q0", "q0"),))
        self.assertIn("TRANSICAO_EPSILON", validar_estrutura(documento).codigos())

    def test_nao_determinismo(self) -> None:
        documento = doc(
            kind="invalid_structure",
            Q=("q0", "q1"), Sigma=("a",),
            delta=(("q0", "a", "q0"), ("q0", "a", "q1"), ("q1", "a", "q0")),
        )
        self.assertIn("NAO_DETERMINISMO", validar_estrutura(documento).codigos())

    def test_f_vazio_e_aviso_nao_erro(self) -> None:
        diagnosticos = validar_estrutura(doc(delta=(("q0", "a", "q0"),)))
        self.assertTrue(diagnosticos.valido)
        self.assertIn("SEM_ESTADOS_FINAIS", diagnosticos.codigos())


class TestRepresentacao(unittest.TestCase):
    def test_normalizacao_parcial(self) -> None:
        afd = afd_ab_sigma_estrelas()
        original = afd.documento_original["delta"]
        normalizado = afd.normalizar()
        self.assertEqual(normalizado.convention, "total")
        self.assertEqual(normalizado.delta[("q0", "b")], "q_poco")
        self.assertEqual(normalizado.delta[("q1", "a")], "q_poco")
        self.assertEqual(afd.documento_original["delta"], original)
        self.assertEqual(len(afd.documento_original["delta"]), 4)

    def test_representacao_invalida_e_rejeitada(self) -> None:
        with self.assertRaises(ErroRepresentacao):
            AFDCanonico.from_documento(doc(kind="invalid_structure", Q0=("q0", "q1")))


class TestSimulacao(unittest.TestCase):
    def test_simulacao_epsilon(self) -> None:
        resultado = afd_ab_sigma_estrelas().simular("")
        self.assertFalse(resultado.aceita)
        self.assertEqual(resultado.estados, ("q0",))
        self.assertEqual(resultado.passos, ())

    def test_simulacao_aceita(self) -> None:
        resultado = afd_ab_sigma_estrelas().simular("aba")
        self.assertTrue(resultado.aceita)
        self.assertEqual(resultado.estados[-1], "q2")

    def test_simulacao_rejeitada_com_sumidouro(self) -> None:
        resultado = afd_ab_sigma_estrelas().simular("aa")
        self.assertFalse(resultado.aceita)
        self.assertTrue(resultado.usou_sumidouro)

    def test_edge_cases_binarios(self) -> None:
        casos = {
            "vazio": (doc(Sigma=("a", "b"), delta=(("q0", "a", "q0"), ("q0", "b", "q0"))),
                      ("", "a", "b"), ("REJEITADA", "REJEITADA", "REJEITADA")),
            "epsilon": (doc(Q=("q0", "s"), Sigma=("a", "b"), F=("q0",),
                            delta=(("q0", "a", "s"), ("q0", "b", "s"),
                                   ("s", "a", "s"), ("s", "b", "s")), claimed_count=4),
                        ("", "a", "b"), ("ACEITA", "REJEITADA", "REJEITADA")),
            "sigma_estrelas": (doc(Sigma=("a", "b"), F=("q0",),
                                   delta=(("q0", "a", "q0"), ("q0", "b", "q0")), claimed_count=2),
                               ("", "a", "b"), ("ACEITA", "ACEITA", "ACEITA")),
            "sigma_mais": (doc(Q=("q0", "q1"), Sigma=("a", "b"), F=("q1",),
                               delta=(("q0", "a", "q1"), ("q0", "b", "q1"),
                                      ("q1", "a", "q1"), ("q1", "b", "q1")), claimed_count=4),
                           ("", "a", "b"), ("REJEITADA", "ACEITA", "ACEITA")),
        }
        for nome, (documento, esperadas, resultados) in casos.items():
            plano = planejar_simulacoes(AFDCanonico.from_documento(documento))
            obtidas = tuple(item.palavra for item in plano)
            self.assertEqual(obtidas, esperadas, nome)
            self.assertEqual(tuple(item.expected_result for item in plano), resultados, nome)

    def test_edge_cases_unarios(self) -> None:
        casos = {
            "vazio": (doc(delta=(("q0", "a", "q0"),)), ("", "a", "aa"),
                      ("REJEITADA", "REJEITADA", "REJEITADA")),
            "epsilon": (doc(Q=("q0", "s"), F=("q0",),
                            delta=(("q0", "a", "s"), ("s", "a", "s")), claimed_count=2),
                        ("", "a", "aa"), ("ACEITA", "REJEITADA", "REJEITADA")),
            "sigma_estrelas": (doc(F=("q0",), delta=(("q0", "a", "q0"),), claimed_count=1),
                               ("", "a", "aa"), ("ACEITA", "ACEITA", "ACEITA")),
            "sigma_mais": (doc(Q=("q0", "q1"), F=("q1",),
                               delta=(("q0", "a", "q1"), ("q1", "a", "q1")), claimed_count=2),
                           ("", "a", "aa"), ("REJEITADA", "ACEITA", "ACEITA")),
        }
        for nome, (documento, esperadas, resultados) in casos.items():
            plano = planejar_simulacoes(AFDCanonico.from_documento(documento))
            self.assertEqual(tuple(item.palavra for item in plano), esperadas, nome)
            self.assertEqual(tuple(item.expected_result for item in plano), resultados, nome)

    def test_limitacoes_de_cobertura(self) -> None:
        plano_vazio = planejar_simulacoes(
            AFDCanonico.from_documento(doc(delta=(("q0", "a", "q0"),)))
        )
        self.assertEqual(
            [item.coverage_limitation for item in plano_vazio[1:]],
            ["NO_NONEMPTY_ACCEPTING_WORD", "NO_NONEMPTY_ACCEPTING_WORD"],
        )
        plano_estrelas = planejar_simulacoes(
            AFDCanonico.from_documento(doc(F=("q0",), delta=(("q0", "a", "q0"),), claimed_count=1))
        )
        self.assertEqual(plano_estrelas[2].coverage_limitation, "NO_NONEMPTY_REJECTING_WORD")

    def test_self_loop_com_ambas_classes(self) -> None:
        plano = planejar_simulacoes(afd_termina_com_1())
        self.assertEqual([item.palavra for item in plano], ["", "1", "0"])
        self.assertEqual(
            [item.expected_result for item in plano], ["REJEITADA", "ACEITA", "REJEITADA"]
        )

    def test_fallback_defensivo_classe_unica(self) -> None:
        afd = AFDCanonico.from_documento(
            doc(
                Q=("q0", "rejeita", "aceita"),
                Sigma=("a", "b"),
                F=("q0", "aceita"),
                delta=(("q0", "a", "rejeita"), ("q0", "b", "aceita"),
                       ("rejeita", "a", "aceita"), ("rejeita", "b", "aceita"),
                       ("aceita", "a", "aceita"), ("aceita", "b", "aceita")),
                claimed_count=6,
            )
        )
        import src.verificadores_v4.simulator as sim

        original_busca = sim.buscar_menor_nao_vazia
        original_enum = sim.enumerar_shortlex

        def controlado(alvo, classe, excluir=None):
            if classe == "negative" and excluir is not None:
                return None
            return original_busca(alvo, classe, excluir)

        def enumeracao_controlada(alvo, classe, excluir=None, limite=None):
            if classe == "negative":
                return None
            return original_enum(alvo, classe, excluir, limite)

        with mock.patch.object(sim, "buscar_menor_nao_vazia", side_effect=controlado), mock.patch.object(
            sim, "enumerar_shortlex", side_effect=enumeracao_controlada
        ):
            plano = sim.planejar_simulacoes(afd)
        self.assertEqual(plano[1].palavra, "b")
        self.assertEqual(plano[2].palavra, "aa")
        self.assertEqual(plano[2].simulation_role, "positive")
        self.assertEqual(plano[2].search_intent, "negative")

    def test_enumeration_shortlex_distinta(self) -> None:
        afd = afd_termina_com_1()
        self.assertEqual(enumerar_shortlex(afd, "positive", excluir="1"), "01")

    def test_classe_unitaria_real_sem_mock(self) -> None:
        """Linguagem {b}: classe aceitante tem exatamente uma palavra nao vazia."""
        afd = AFDCanonico.from_documento(
            doc(
                Q=("q0", "q1", "q2"),
                Sigma=("a", "b"),
                Q0=("q0",),
                F=("q1",),
                delta=(
                    ("q0", "a", "q2"), ("q0", "b", "q1"),
                    ("q1", "a", "q2"), ("q1", "b", "q2"),
                    ("q2", "a", "q2"), ("q2", "b", "q2"),
                ),
                claimed_count=6,
            )
        )
        # API real: nenhuma funcao e substituida por mock.
        self.assertEqual(buscar_menor_nao_vazia(afd, "positive"), "b")
        self.assertIsNone(enumerar_shortlex(afd, "positive", excluir="b"))
        self.assertEqual(buscar_menor_nao_vazia(afd, "negative"), "a")

        plano = planejar_simulacoes(afd)
        self.assertEqual([item.palavra for item in plano], ["", "b", "a"])
        self.assertEqual(
            [item.expected_result for item in plano],
            ["REJEITADA", "ACEITA", "REJEITADA"],
        )
        self.assertEqual(
            [item.simulation_role for item in plano],
            ["epsilon", "positive", "negative"],
        )
        self.assertEqual(
            [item.coverage_limitation for item in plano], [None, None, None]
        )
        self.assertTrue(plano[2].resultado.aceita is False)

    def test_segunda_palavra_no_limite_2n(self) -> None:
        """Linguagem (aaa)*: n=3, w1=aaa e w2=aaaaaa, exatamente 2n."""
        afd = AFDCanonico.from_documento(
            doc(
                Q=("q0", "q1", "q2"),
                Sigma=("a",),
                Q0=("q0",),
                F=("q0",),
                delta=(("q0", "a", "q1"), ("q1", "a", "q2"), ("q2", "a", "q0")),
                claimed_count=3,
            )
        )
        self.assertEqual(buscar_menor_nao_vazia(afd, "positive"), "aaa")
        self.assertEqual(enumerar_shortlex(afd, "positive", excluir="aaa"), "aaaaaa")


class TestEquivalencia(unittest.TestCase):
    def test_equivalencia_estruturalmente_diferentes(self) -> None:
        parcial = afd_ab_sigma_estrelas()
        equivalente, contra = afds_equivalentes(parcial, parcial.normalizar())
        self.assertTrue(equivalente)
        self.assertIsNone(contra)

    def test_nao_equivalencia_com_contraexemplo(self) -> None:
        estrelas = AFDCanonico.from_documento(
            doc(Sigma=("a",), F=("q0",), delta=(("q0", "a", "q0"),), claimed_count=1)
        )
        vazio = AFDCanonico.from_documento(doc(delta=(("q0", "a", "q0"),)))
        equivalente, contra = afds_equivalentes(estrelas, vazio)
        self.assertFalse(equivalente)
        self.assertEqual(contra, "")

    def test_alfabetos_diferentes_exigem_politica(self) -> None:
        um = AFDCanonico.from_documento(
            doc(F=("q0",), delta=(("q0", "a", "q0"),), claimed_count=1)
        )
        dois = AFDCanonico.from_documento(
            doc(Sigma=("a", "b"), F=("q0",),
                delta=(("q0", "a", "q0"), ("q0", "b", "q0")), claimed_count=2)
        )
        with self.assertRaises(ValueError):
            afds_equivalentes(um, dois)
        equivalente, _ = afds_equivalentes(um, dois, politica_alfabetos="uniao")
        self.assertFalse(equivalente)


class TestTransformacoes(unittest.TestCase):
    def test_t2a_sumidouro_alcancavel(self) -> None:
        antes = afd_ab_sigma_estrelas()
        resultado = verificar_t2a(antes, antes.normalizar())
        self.assertTrue(resultado.valida, resultado.mensagens)

    def test_t2b_pares_em_estados_inalcancaveis(self) -> None:
        antes = AFDCanonico.from_documento(
            doc(
                kind="afd_partial", convention="partial_implicit_sink",
                Q=("q0", "inalcancavel"), Sigma=("a", "b"), F=("q0",),
                delta=(("q0", "a", "q0"), ("q0", "b", "q0")), claimed_count=2,
            )
        )
        resultado = verificar_t2b(antes, antes.normalizar())
        self.assertTrue(resultado.valida, resultado.mensagens)

    def test_t2b_rejeitada_com_par_alcancavel(self) -> None:
        antes = afd_ab_sigma_estrelas()
        resultado = verificar_t2b(antes, antes.normalizar())
        self.assertFalse(resultado.valida)
        self.assertTrue(any("T2b rejeitada" in mensagem for mensagem in resultado.mensagens))

    def test_t1_sem_completar_transicoes(self) -> None:
        antes = AFDCanonico.from_documento(
            doc(
                kind="afd_partial", convention="partial_implicit_sink",
                Q=("q0", "inalcancavel"), Sigma=("a", "b"), F=("q0",),
                delta=(("q0", "a", "q0"), ("q0", "b", "q0")), claimed_count=2,
            )
        )
        depois = AFDCanonico.from_documento(
            doc(
                kind="afd_partial", convention="partial_implicit_sink",
                Q=("q0", "inalcancavel", "novo"), Sigma=("a", "b"), F=("q0",),
                delta=(("q0", "a", "q0"), ("q0", "b", "q0")), claimed_count=2,
            )
        )
        resultado = verificar_t1(antes, depois)
        self.assertTrue(resultado.valida, resultado.mensagens)

    def test_t3_duplicacao_equivalente(self) -> None:
        antes = AFDCanonico.from_documento(
            doc(F=("q0",), delta=(("q0", "a", "q0"),), claimed_count=1)
        )
        depois = AFDCanonico.from_documento(
            doc(Q=("q0", "copia"), F=("q0", "copia"),
                delta=(("q0", "a", "q0"), ("copia", "a", "copia")), claimed_count=2)
        )
        resultado = verificar_t3(antes, depois)
        self.assertTrue(resultado.valida, resultado.mensagens)

    def test_t4_renomeacao(self) -> None:
        antes = afd_termina_com_1()
        depois = AFDCanonico.from_documento(
            doc(
                Q=("A", "B"), Sigma=("0", "1"), Q0=("A",), F=("B",),
                delta=(("A", "0", "A"), ("A", "1", "B"),
                       ("B", "0", "A"), ("B", "1", "B")), claimed_count=4,
            )
        )
        resultado = verificar_t4(antes, depois)
        self.assertTrue(resultado.valida, resultado.mensagens)

    def test_t4_renomeacao_de_simbolos(self) -> None:
        antes = afd_termina_com_1()
        depois = AFDCanonico.from_documento(
            doc(
                Q=("A", "B"), Sigma=("a", "b"), Q0=("A",), F=("B",),
                delta=(("A", "a", "A"), ("A", "b", "B"),
                       ("B", "a", "A"), ("B", "b", "B")), claimed_count=4,
            )
        )
        resultado = verificar_t4(antes, depois)
        self.assertTrue(resultado.valida, resultado.mensagens)


if __name__ == "__main__":
    unittest.main()
