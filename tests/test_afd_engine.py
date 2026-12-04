"""Testes unitários do motor simbólico de AFD."""

from __future__ import annotations

import unittest

from src.afd_engine import AFD, validar_especificacao_afd
from src.afd_models import EspecificacaoAFD, Transicao


class TestMotorAFD(unittest.TestCase):
    """Testa representação formal, validação estrutural e simulação de AFDs."""

    def _criar_afd_termina_em_1(self) -> AFD:
        return AFD(
            estados=["q0", "q1"],
            alfabeto=["0", "1"],
            transicoes={
                ("q0", "0"): "q0",
                ("q0", "1"): "q1",
                ("q1", "0"): "q0",
                ("q1", "1"): "q1",
            },
            estado_inicial="q0",
            estados_finais=["q1"],
            nome="TerminaEm1",
            exigir_completude=True,
        )

    def test_validacao_afd_completo_e_simulacao_basica(self) -> None:
        afd = self._criar_afd_termina_em_1()
        self.assertTrue(afd.validacao.valido_como_afd)
        self.assertTrue(afd.validacao.deterministico)
        self.assertTrue(afd.validacao.completo)
        self.assertEqual(afd.listar_estados_finais(), ["q1"])
        self.assertTrue(afd.eh_estado_final("q1"))
        self.assertFalse(afd.eh_estado_final("q0"))

        res_aceita = afd.simular("1101")
        self.assertTrue(res_aceita.sucesso_execucao)
        self.assertTrue(res_aceita.aceita)
        self.assertEqual(res_aceita.estado_final_alcancado, "q1")
        self.assertEqual(len(res_aceita.passos), 4)
        self.assertIn("ACEITA", res_aceita.explicacao_didatica())

        res_rejeita = afd.simular("100")
        self.assertTrue(res_rejeita.sucesso_execucao)
        self.assertFalse(res_rejeita.aceita)
        self.assertEqual(res_rejeita.estado_final_alcancado, "q0")
        self.assertIn("REJEITADA", res_rejeita.explicacao_didatica())

    def test_simulacao_palavra_vazia_epsilon(self) -> None:
        afd_nao_aceita_vazia = self._criar_afd_termina_em_1()
        for entrada in ("", "ε", "epsilon"):
            res = afd_nao_aceita_vazia.simular(entrada)
            self.assertTrue(res.sucesso_execucao)
            self.assertFalse(res.aceita)
            self.assertEqual(res.estado_final_alcancado, "q0")
            self.assertEqual(res.passos, [])

        afd_par_de_uns = AFD(
            estados=["q0", "q1"],
            alfabeto=["0", "1"],
            transicoes={
                ("q0", "0"): "q0",
                ("q0", "1"): "q1",
                ("q1", "0"): "q1",
                ("q1", "1"): "q0",
            },
            estado_inicial="q0",
            estados_finais=["q0"],
        )
        res_vazia = afd_par_de_uns.simular("ε")
        self.assertTrue(res_vazia.sucesso_execucao)
        self.assertTrue(res_vazia.aceita)
        self.assertEqual(res_vazia.estado_final_alcancado, "q0")

    def test_simulacao_tres_estados_termina_em_01(self) -> None:
        afd = AFD(
            estados=["q0", "q1", "q2"],
            alfabeto=["0", "1"],
            transicoes={
                ("q0", "0"): "q1",
                ("q0", "1"): "q0",
                ("q1", "0"): "q1",
                ("q1", "1"): "q2",
                ("q2", "0"): "q1",
                ("q2", "1"): "q0",
            },
            estado_inicial="q0",
            estados_finais=["q2"],
        )
        self.assertTrue(afd.simular("01").aceita)
        self.assertTrue(afd.simular("11001").aceita)
        self.assertFalse(afd.simular("010").aceita)
        self.assertFalse(afd.simular("1").aceita)

    def test_erro_simbolo_fora_do_alfabeto(self) -> None:
        afd = self._criar_afd_termina_em_1()
        res = afd.simular("10a1")
        self.assertFalse(res.sucesso_execucao)
        self.assertFalse(res.aceita)
        self.assertIsNotNone(res.erro)
        self.assertIn("'a'", res.erro or "")

    def test_afd_incompleto_e_completamento_com_poco(self) -> None:
        afd = AFD(
            estados=["q0", "q1"],
            alfabeto=["x", "y"],
            transicoes=[
                Transicao("q0", "x", "q1"),
                Transicao("q1", "y", "q0"),
            ],
            estado_inicial="q0",
            estados_finais=["q1"],
            exigir_completude=False,
        )
        self.assertTrue(afd.validacao.valido_como_afd)
        self.assertTrue(afd.validacao.deterministico)
        self.assertFalse(afd.validacao.completo)
        self.assertEqual(afd.validacao.transicoes_ausentes, [("q0", "y"), ("q1", "x")])

        res_falha = afd.simular("xyy")
        self.assertFalse(res_falha.sucesso_execucao)
        self.assertIn("Transição indefinida", res_falha.erro or "")

        afd_completo = afd.completar_com_estado_poco()
        self.assertTrue(afd_completo.validacao.completo)
        self.assertIn("q_poco", afd_completo.estados)
        self.assertTrue(afd_completo.simular("x").aceita)
        res_rejeita = afd_completo.simular("xyy")
        self.assertTrue(res_rejeita.sucesso_execucao)
        self.assertFalse(res_rejeita.aceita)
        self.assertEqual(res_rejeita.estado_final_alcancado, "q_poco")

    def test_deteccao_nao_determinismo(self) -> None:
        spec = EspecificacaoAFD(
            estados=["A", "B"],
            alfabeto=["0", "1"],
            transicoes=[
                Transicao("A", "0", "A"),
                Transicao("A", "1", "B"),
                Transicao("B", "0", "A"),
                Transicao("B", "1", "A"),
                Transicao("B", "1", "B"),
            ],
            estado_inicial="A",
            estados_finais=["B"],
        )
        val = validar_especificacao_afd(spec)
        self.assertFalse(val.valido_como_afd)
        self.assertFalse(val.deterministico)
        self.assertIn(("B", "1"), val.conflitos_nao_deterministicos)
        self.assertEqual(val.conflitos_nao_deterministicos[("B", "1")], ["A", "B"])

        with self.assertRaises(ValueError):
            AFD.de_especificacao(spec)

    def test_deteccao_transicao_epsilon_e_erros_estruturais(self) -> None:
        spec = EspecificacaoAFD(
            estados=["q0", "q1", "q2"],
            alfabeto=["0", "1", "ε"],
            transicoes=[
                Transicao("q0", "ε", "q1"),
                Transicao("q0", "2", "q9"),
            ],
            estado_inicial="q_inexistente",
            estados_finais=["q_final_invalido"],
        )
        val = validar_especificacao_afd(spec)
        codigos = {e.codigo for e in val.erros}
        self.assertFalse(val.valido_como_afd)
        self.assertFalse(val.deterministico)
        self.assertIn("SIMBOLO_EPSILON_NO_ALFABETO", codigos)
        self.assertIn("ESTADO_INICIAL_FORA_DE_Q", codigos)
        self.assertIn("ESTADO_FINAL_FORA_DE_Q", codigos)
        self.assertIn("TRANSICAO_EPSILON", codigos)
        self.assertIn("TRANSICAO_SIMBOLO_FORA_DE_SIGMA", codigos)
        self.assertIn("TRANSICAO_DESTINO_INVALIDO", codigos)

    def test_deteccao_estados_inalcancaveis_e_sem_finais(self) -> None:
        spec = EspecificacaoAFD(
            estados=["q0", "q1", "q_isolado"],
            alfabeto=["0"],
            transicoes=[
                Transicao("q0", "0", "q1"),
                Transicao("q1", "0", "q1"),
                Transicao("q_isolado", "0", "q_isolado"),
            ],
            estado_inicial="q0",
            estados_finais=[],
        )
        val = validar_especificacao_afd(spec)
        self.assertTrue(val.valido_como_afd)
        self.assertEqual(val.estados_inalcancaveis, ["q_isolado"])
        codigos_aviso = {a.codigo for a in val.avisos}
        self.assertIn("ESTADOS_INALCANCAVEIS", codigos_aviso)
        self.assertIn("SEM_ESTADOS_FINAIS", codigos_aviso)


if __name__ == "__main__":
    unittest.main()
