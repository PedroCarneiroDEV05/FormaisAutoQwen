"""Testes unitários para o parser textual e JSON de AFDs."""

from __future__ import annotations

import unittest
from pathlib import Path

from src.afd_engine import AFD, validar_especificacao_afd
from src.afd_parser import carregar_afd_de_arquivo, parse_afd_de_json, parse_afd_de_texto

RAIZ_PROJETO = Path(__file__).resolve().parent.parent


class TestParserAFD(unittest.TestCase):
    """Testa conversão de representações textuais e JSON para EspecificacaoAFD."""

    def test_parse_texto_didatico(self) -> None:
        texto = """
        # Exemplo de comentário
        nome = AFD_Par_De_As
        Q = {q0, q1}
        Sigma = {a, b}
        q0 = q0
        F = {q0}
        delta(q0, a) = q1
        δ(q0, b) -> q0
        q1, a -> q0
        q1, b -> q1
        """
        spec = parse_afd_de_texto(texto)
        afd = AFD.de_especificacao(spec, exigir_completude=True)
        self.assertEqual(afd.nome, "AFD_Par_De_As")
        self.assertTrue(afd.simular("aa").aceita)
        self.assertTrue(afd.simular("aba").aceita)
        self.assertTrue(afd.simular("baba").aceita)
        self.assertFalse(afd.simular("ab").aceita)
        self.assertFalse(afd.simular("a").aceita)

    def test_parse_json_formatos_alternativos(self) -> None:
        json_aninhado = """
        {
          "Q": ["s0", "s1"],
          "Σ": ["0", "1"],
          "q0": "s0",
          "F": ["s1"],
          "δ": {
            "s0": {"0": "s0", "1": "s1"},
            "s1": {"0": "s1", "1": "s1"}
          }
        }
        """
        spec = parse_afd_de_json(json_aninhado)
        afd = AFD.de_especificacao(spec, exigir_completude=True)
        self.assertTrue(afd.simular("0010").aceita)
        self.assertFalse(afd.simular("000").aceita)

    def test_carregar_arquivos_exemplo(self) -> None:
        spec_valido = carregar_afd_de_arquivo(RAIZ_PROJETO / "examples" / "afd_termina_em_1.json")
        val_ok = validar_especificacao_afd(spec_valido)
        self.assertTrue(val_ok.valido_como_afd)
        self.assertTrue(val_ok.completo)

        spec_invalido = carregar_afd_de_arquivo(RAIZ_PROJETO / "examples" / "afd_nao_deterministico.json")
        val_err = validar_especificacao_afd(spec_invalido)
        self.assertFalse(val_err.valido_como_afd)
        self.assertFalse(val_err.deterministico)
        self.assertFalse(val_err.completo)


if __name__ == "__main__":
    unittest.main()
