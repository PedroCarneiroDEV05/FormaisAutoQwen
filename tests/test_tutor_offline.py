"""Testes do TutorAFD e integração opcional Qwen3-0.6B/LoRA em modo offline."""

from __future__ import annotations

import tempfile
import unittest
from pathlib import Path

from src.qwen_client import QwenConfig, validar_diretorio_adaptador
from src.tutor import TutorAFD


class TestTutorOffline(unittest.TestCase):
    """Garante operação independente do motor simbólico mesmo sem Qwen/PyTorch disponíveis."""

    def test_fluxo_completo_tutor_offline(self) -> None:
        tutor = TutorAFD(QwenConfig(adapter_path=None))

        validacao = tutor.carregar_afd_texto(
            """
            Q = {q0, q1}
            Sigma = {0, 1}
            q0 = q0
            F = {q1}
            delta(q0, 0) = q0
            delta(q0, 1) = q1
            """
        )
        self.assertTrue(validacao.valido_como_afd)
        self.assertFalse(validacao.completo)

        res_ok = tutor.simular_palavra("01")
        self.assertTrue(res_ok.sucesso_execucao)
        self.assertTrue(res_ok.aceita)

        validacao_completa = tutor.completar_afd_atual()
        self.assertTrue(validacao_completa.completo)
        res_rejeitada = tutor.simular_palavra("10")
        self.assertTrue(res_rejeitada.sucesso_execucao)
        self.assertFalse(res_rejeitada.aceita)

        resp_chat = tutor.perguntar("Qual é a definição atual do autômato?")
        self.assertEqual(resp_chat.origem, "simbolico")
        self.assertFalse(resp_chat.llm_disponivel)
        self.assertIn("q0", resp_chat.texto)
        self.assertIn("q_poco", resp_chat.texto)

    def test_bloqueio_simulacao_quando_afd_invalido(self) -> None:
        tutor = TutorAFD()
        val = tutor.carregar_afd_texto(
            """
            Q = {A, B}
            Sigma = {0, 1}
            q0 = A
            F = {B}
            A, 0 -> A
            A, 1 -> B
            B, 1 -> A
            B, 1 -> B
            """
        )
        self.assertFalse(val.valido_como_afd)
        with self.assertRaises(ValueError):
            tutor.simular_palavra("11")

    def test_validacao_diretorio_adaptador_lora(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            pasta = Path(tmp)
            ok_vazio, _ = validar_diretorio_adaptador(pasta)
            self.assertFalse(ok_vazio)

            (pasta / "adapter_config.json").write_text("{}", encoding="utf-8")
            ok_sem_pesos, _ = validar_diretorio_adaptador(pasta)
            self.assertFalse(ok_sem_pesos)

            (pasta / "adapter_model.safetensors").write_bytes(b"mock")
            ok_valido, _ = validar_diretorio_adaptador(pasta)
            self.assertTrue(ok_valido)

        status = TutorAFD(QwenConfig(adapter_path="caminho/inexistente")).status_modelo()
        self.assertFalse(status.pronto_para_carregar)


if __name__ == "__main__":
    unittest.main()
