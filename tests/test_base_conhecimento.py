"""Testes da base de conhecimento formal confiável e sua integração ao TutorAFD."""

from __future__ import annotations

import unittest

from unittest.mock import MagicMock

from src.base_conhecimento import (
    consultar_conhecimento,
    obter_afd_termina_em_1,
    validar_explicacao_neural,
)
from src.qwen_client import QwenConfig, RespostaLLM
from src.tutor import TutorAFD
from src.web_ui import HTML_PAGINA


class TestBaseConhecimento(unittest.TestCase):
    """Verifica cobertura conceitual, exemplos formais e validação de explicações."""

    def test_dez_perguntas_obrigatorias_offline(self) -> None:
        tutor = TutorAFD(QwenConfig(adapter_path=None))

        r1 = tutor.perguntar("O que é um AFD?")
        self.assertEqual(r1.origem, "conhecimento_formal")
        self.assertIn("M = (Q, Σ, δ, q0, F)", r1.texto)
        self.assertIn("δ: Q × Σ → Q", r1.texto)

        r2 = tutor.perguntar("Quais são os cinco componentes de um AFD?")
        self.assertEqual(r2.origem, "conhecimento_formal")
        for termo in ("Q", "Σ", "δ", "q0", "F"):
            self.assertIn(termo, r2.texto)

        r3 = tutor.perguntar("O que é um AFN?")
        self.assertEqual(r3.origem, "conhecimento_formal")
        self.assertIn("P(Q)", r3.texto)
        self.assertIn("AFN-ε", r3.texto)

        r4 = tutor.perguntar("Qual a diferença entre AFD e AFN?")
        self.assertEqual(r4.origem, "conhecimento_formal")
        self.assertIn("Q × Σ → Q", r4.texto)
        self.assertIn("Q × Σ → P(Q)", r4.texto)

        r5 = tutor.perguntar("O que é uma função de transição?")
        self.assertEqual(r5.origem, "conhecimento_formal")
        self.assertIn("δ*", r5.texto)

        r6 = tutor.perguntar("O que significa δ: Q × Σ → Q?")
        self.assertEqual(r6.origem, "conhecimento_formal")
        self.assertIn("produto cartesiano Q × Σ", r6.texto)

        r7 = tutor.perguntar("Me dê um exemplo de AFD.")
        self.assertEqual(r7.origem, "conhecimento_formal")
        self.assertIn("1101: aceita", r7.texto)
        self.assertIn("100: rejeitada", r7.texto)
        self.assertIn("111: aceita", r7.texto)
        self.assertIn("000: rejeitada", r7.texto)

        r8 = tutor.perguntar(
            "A palavra 1101 é aceita pelo AFD que reconhece palavras binárias terminadas em 1?"
        )
        self.assertEqual(r8.origem, "simbolico")
        self.assertIn("ACEITA", r8.texto)

        r9 = tutor.perguntar("A palavra 100 é aceita pelo mesmo AFD?")
        self.assertEqual(r9.origem, "simbolico")
        self.assertIn("REJEITADA", r9.texto)

        r10 = tutor.perguntar("Faça a simulação passo a passo da palavra 1101.")
        self.assertEqual(r10.origem, "simbolico")
        self.assertIn("ACEITA", r10.texto)
        self.assertIn("q0", r10.texto)
        self.assertIn("q1", r10.texto)

    def test_afd_exemplo_motor_simbolico(self) -> None:
        afd = obter_afd_termina_em_1()
        self.assertTrue(afd.simular("1101").aceita)
        self.assertFalse(afd.simular("100").aceita)
        self.assertTrue(afd.simular("111").aceita)
        self.assertFalse(afd.simular("000").aceita)

    def test_validador_bloqueia_alucinacoes_e_residuos(self) -> None:
        consulta = consultar_conhecimento("O que é um AFD?")
        assert consulta is not None
        self.assertFalse(
            validar_explicacao_neural(
                "Um AFD tem quatro componentes. Conteudo esperado: explicar.",
                consulta,
            )
        )
        self.assertFalse(
            validar_explicacao_neural(
                "Um AFD é distinto de um automaton de Kadanoff.",
                consulta,
            )
        )
        self.assertTrue(
            validar_explicacao_neural(
                "Um AFD possui estados Q, alfabeto Σ, transição δ, inicial q0 e finais F.",
                consulta,
            )
        )

    def test_pergunta_fora_da_base_retorna_none(self) -> None:
        self.assertIsNone(consultar_conhecimento("Quem inventou o teorema de Rice?"))

    def test_onze_perguntas_auditoria_e_intencao(self) -> None:
        tutor = TutorAFD(QwenConfig(adapter_path=None))

        # 1. Definição concisa de AFD (não deve despejar exemplo binário completo)
        r1 = tutor.perguntar("O que é um AFD?")
        self.assertEqual(r1.origem, "conhecimento_formal")
        self.assertIn("M = (Q, Σ, δ, q0, F)", r1.texto)
        self.assertNotIn("1101: aceita", r1.texto)

        # 2. Cinco componentes
        r2 = tutor.perguntar("Quais são os cinco componentes de um AFD?")
        self.assertEqual(r2.origem, "conhecimento_formal")
        self.assertIn("Os Cinco Componentes de um AFD", r2.texto)

        # 3. Por que um AFD é determinístico?
        r3 = tutor.perguntar("Por que um AFD é determinístico?")
        self.assertEqual(r3.origem, "conhecimento_formal")
        self.assertIn("Por que um AFD é Determinístico", r3.texto)
        self.assertNotIn("1101: aceita", r3.texto)

        # 4. O que significa ter exatamente um próximo estado?
        r4 = tutor.perguntar(
            "O que significa ter exatamente um próximo estado para cada símbolo?"
        )
        self.assertEqual(r4.origem, "conhecimento_formal")
        self.assertIn("Determinístico", r4.texto)

        # 5. Duas transições para o mesmo símbolo
        r5 = tutor.perguntar(
            "O que aconteceria se existissem duas transições possíveis para o mesmo símbolo?"
        )
        self.assertEqual(r5.origem, "conhecimento_formal")
        self.assertIn("AFN", r5.texto)

        # 6. Transição não definida
        r6 = tutor.perguntar("O que acontece quando uma transição não está definida?")
        self.assertEqual(r6.origem, "conhecimento_formal")
        self.assertIn("estado poço", r6.texto)
        self.assertIn("rejeitada", r6.texto)

        # 7. Critério geral de aceitação
        r7 = tutor.perguntar("Como sei se uma palavra é aceita por um AFD?")
        self.assertEqual(r7.origem, "conhecimento_formal")
        self.assertIn("δ*(q0, w) ∈ F", r7.texto)

        # 8. Estado inicial vs estado final
        r8 = tutor.perguntar("Qual é a diferença entre estado inicial e estado final?")
        self.assertEqual(r8.origem, "conhecimento_formal")
        self.assertIn("q0 ∈ Q", r8.texto)
        self.assertIn("F ⊆ Q", r8.texto)

        # 9. Diferença entre AFD e AFN
        r9 = tutor.perguntar("Qual é a diferença entre AFD e AFN?")
        self.assertEqual(r9.origem, "conhecimento_formal")
        self.assertIn("P(Q)", r9.texto)

        # 10. Funcionamento passo a passo
        r10 = tutor.perguntar("Pode explicar o funcionamento de um AFD passo a passo?")
        self.assertEqual(r10.origem, "conhecimento_formal")
        self.assertIn("Passo a Passo", r10.texto)

        # 11. Determinismo em linguagem simples (incluindo a pergunta exata observada)
        r11 = tutor.perguntar(
            "Pode explicar determinismo de uma maneira simples, como para alguém que está aprendendo pela primeira vez?"
        )
        self.assertEqual(r11.origem, "conhecimento_formal")
        self.assertIn("Forma Simples", r11.texto)

        r_obs = tutor.perguntar(
            "Não entendi por que o AFD precisa ter exatamente um próximo estado para cada símbolo. "
            "Pode explicar de uma maneira simples, como se eu estivesse aprendendo isso pela primeira vez?"
        )
        self.assertEqual(r_obs.origem, "conhecimento_formal")
        self.assertIn("Forma Simples", r_obs.texto)
        self.assertNotIn("1101: aceita", r_obs.texto)

    def test_compactacao_historico_para_qwen(self) -> None:
        tutor = TutorAFD(QwenConfig(adapter_path=None))
        tutor.perguntar("O que é um AFD?")
        hist = tutor._historico_para_qwen()
        self.assertEqual(len(hist), 2)
        self.assertIn("(resposta formal já entregue)", hist[1]["content"])
        self.assertNotIn("M = (Q, Σ, δ, q0, F)", hist[1]["content"])

    def test_validador_exige_pertinencia_a_intencao(self) -> None:
        consulta = consultar_conhecimento("Por que um AFD é determinístico?")
        assert consulta is not None
        # Resposta que menciona δ e único, mas sem termos de intenção do determinismo
        self.assertFalse(
            validar_explicacao_neural("δ retorna um único item.", consulta)
        )
        self.assertTrue(
            validar_explicacao_neural(
                "Um AFD é determinístico porque δ define um único próximo estado sem dúvida.",
                consulta,
            )
        )

    def test_saudacoes_sem_chamar_qwen(self) -> None:
        tutor = TutorAFD(QwenConfig(adapter_path=None))
        mock_qwen = MagicMock()
        mock_qwen.esta_carregado = True
        tutor.qwen = mock_qwen

        for saudacao in ("oi", "olá", "bom dia", "tudo bem?"):
            resp = tutor.perguntar(saudacao)
            self.assertEqual(resp.origem, "sistema")
            self.assertIn("FormaisAutoQwen V4", resp.texto)
            self.assertNotIn("[Aviso — Geração Neural Não Verificada]", resp.texto)

        mock_qwen.responder.assert_not_called()

    def test_aviso_neural_somente_em_geracao_nao_verificada(self) -> None:
        tutor = TutorAFD(QwenConfig(adapter_path=None))
        tutor.carregar_afd_texto(
            "Q={q0,q1}\nSigma={0,1}\nq0=q0\nF={q1}\ndelta(q0,0)=q0\ndelta(q0,1)=q1\n"
        )
        mock_qwen = MagicMock()
        mock_qwen.esta_carregado = True
        mock_qwen.responder.return_value = RespostaLLM(
            sucesso=True,
            texto="Resposta livre de teste.",
            modelo_utilizado="Qwen/Qwen3-0.6B",
        )
        tutor.qwen = mock_qwen

        # Fora da base (mesmo com AFD carregado) -> deve conter aviso exatamente 1 vez
        r_neural = tutor.perguntar("Explique o teorema de Myhill-Nerode.")
        self.assertEqual(r_neural.origem, "qwen")
        self.assertEqual(r_neural.texto.count("[Aviso — Geração Neural Não Verificada]"), 1)

        # Conhecimento formal validado -> não deve conter aviso neural
        r_formal = tutor.perguntar("O que é um AFD?")
        self.assertEqual(r_formal.origem, "conhecimento_formal")
        self.assertNotIn("[Aviso — Geração Neural Não Verificada]", r_formal.texto)

        # Simulação simbólica -> não deve conter aviso neural
        r_sim = tutor.perguntar(
            "A palavra 1101 é aceita pelo AFD que reconhece palavras binárias terminadas em 1?"
        )
        self.assertEqual(r_sim.origem, "simbolico")
        self.assertNotIn("[Aviso — Geração Neural Não Verificada]", r_sim.texto)

    def test_repeticao_voluntaria_sem_duplicacao_acidental(self) -> None:
        tutor = TutorAFD(QwenConfig(adapter_path=None))
        p = "A palavra 1101 é aceita pelo AFD que reconhece palavras binárias terminadas em 1?"
        r1 = tutor.perguntar(p)
        r2 = tutor.perguntar(p)
        self.assertEqual(r1.origem, "simbolico")
        self.assertEqual(r2.origem, "simbolico")
        self.assertEqual(len(tutor.historico_chat), 4)
        self.assertEqual(tutor.historico_chat[0]["content"], p)
        self.assertEqual(tutor.historico_chat[2]["content"], p)

    def test_interface_identifica_versao_v4(self) -> None:
        self.assertIn("FormaisAutoQwen V4 — Tutor de AFDs", HTML_PAGINA)
        self.assertNotIn("FormaisAutoQwen V3", HTML_PAGINA)


if __name__ == "__main__":
    unittest.main()
