"""Testes da correção AUD-001..AUD-007 da Fase 3 V4."""

from __future__ import annotations

import hashlib
import json
import re
import sys
import tempfile
import unittest
from collections import Counter
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
if str(RAIZ) not in sys.path:
    sys.path.insert(0, str(RAIZ))

from src.geradores_v4.fase3.adapter import converter_arquivo, converter_registro, validar_exemplo  # noqa: E402
from src.geradores_v4.fase3.auditoria import auditar_dataset, verificar_autossuficiencia  # noqa: E402
from src.geradores_v4.fase3.dataset import gerar_dataset  # noqa: E402
from src.verificadores_v4 import validar_estrutura  # noqa: E402


def _norm(texto: str) -> str:
    texto = re.sub(r"[A-Z]\d+_[0-9a-f]{16}", "<ID>", texto, flags=re.I)
    texto = re.sub(r"\{.*?\}", "<DOC>", texto)
    texto = re.sub(r"'[^']*'", "<WORD>", texto)
    texto = re.sub(r"[^a-z0-9 ]+", " ", texto.lower())
    return " ".join(texto.split())


class TestCorrecaoFase3(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.tmp = tempfile.TemporaryDirectory()
        cls.diretorio = Path(cls.tmp.name) / "corrigida"
        cls.resultado = gerar_dataset(cls.diretorio)
        cls.registros = [
            json.loads(linha)
            for linha in (cls.diretorio / "dataset.jsonl").read_text(encoding="utf-8").splitlines()
        ]

    @classmethod
    def tearDownClass(cls) -> None:
        cls.tmp.cleanup()

    def test_quantitativos_e_splits(self) -> None:
        contagem = Counter(item["task_category"] for item in self.registros)
        self.assertEqual(contagem["regular_com_afd"], 576)
        self.assertEqual(contagem["EQ"], 8)
        self.assertEqual(contagem["conceitual_sem_afd"], 144)
        self.assertEqual(contagem["fundamento"], 92)
        self.assertEqual(contagem["portador_erro"], 168)
        self.assertEqual(contagem["composta"], 48)
        splits = Counter(item["split"] for item in self.registros)
        self.assertEqual(splits["train"], 384)
        self.assertEqual(splits["validation"], 184)
        self.assertEqual(splits["test_structural"], 288)
        self.assertEqual(splits["test_conceptual"], 180)

    def test_autossuficiencia_aprovada(self) -> None:
        self.assertEqual(verificar_autossuficiencia(self.registros), [])
        resultado = auditar_dataset(self.registros, k=0)
        self.assertTrue(resultado["coerente"], resultado["erros"])
        self.assertTrue(resultado["autossuficiencia"]["coerente"])

    def test_prompts_regulares_contem_contexto(self) -> None:
        regulares = [item for item in self.registros if item["task_category"] == "regular_com_afd"]
        for item in regulares:
            if item["task_code"] == "CONSTRUCAO":
                self.assertIn("Definicao da linguagem:", item["prompt"])
                self.assertNotIn('"delta"', item["prompt"])
            else:
                self.assertTrue(
                    "AFD:" in item["prompt"] or "Documento AFD:" in item["prompt"],
                    item["task_id"],
                )
            self.assertNotIn(item["reference_answer"][:30], item["prompt"])

    def test_prompt_eq_contem_dois_afds(self) -> None:
        eqs = [item for item in self.registros if item["task_category"] == "EQ"]
        self.assertEqual(len(eqs), 8)
        for item in eqs:
            self.assertGreaterEqual(item["prompt"].count('"schema_version"'), 2)
            self.assertNotIn("EQUIVALENTES", item["prompt"])

    def test_compostos_autossuficientes(self) -> None:
        compostos = [item for item in self.registros if item["task_category"] == "composta"]
        for item in compostos:
            self.assertIn("Instancia A", item["prompt"])
            self.assertIn("Instancia B", item["prompt"])

    def test_erros_isolados(self) -> None:
        erros = [item for item in self.registros if item["task_category"] == "portador_erro"]
        self.assertEqual(len(erros), 168)
        for item in erros:
            codigo = item["metadata"]["erro_codigo"]
            self.assertEqual(item["metadata"]["erros_secundarios"], [], item["task_id"])
            diagnosticos = validar_estrutura(item["metadata"]["documento_invalido"])
            self.assertIn(codigo, diagnosticos.codigos())
            self.assertEqual(
                set(item.codigo for item in diagnosticos.erros),
                {codigo},
                item["task_id"],
            )
            self.assertTrue(validar_estrutura(item["metadata"]["documento_corrigido"]).valido)

    def test_auxiliares_rastreaveis(self) -> None:
        catalogo = json.loads((self.diretorio / "catalogo_realizacoes.json").read_text(encoding="utf-8"))
        ids = {item["realization_id"] for item in catalogo["aux_erro"]}
        conceituais_erro = [
            item for item in self.registros
            if item["task_category"] == "portador_erro" and item["split"] == "test_conceptual"
        ]
        self.assertEqual(len(conceituais_erro), 24)
        for item in conceituais_erro:
            self.assertIn(item["source_ids"][0], ids)

    def test_diversidade_melhorada(self) -> None:
        prompts = {_norm(item["prompt"]) for item in self.registros}
        respostas = {_norm(item["reference_answer"]) for item in self.registros}
        self.assertGreater(len(prompts), 500)
        self.assertGreater(len(respostas), 200)
        self.assertEqual(len({item["task_id"] for item in self.registros}), 1036)
        self.assertEqual(len({item["prompt"] for item in self.registros}), 1036)

    def test_adapter_contrato(self) -> None:
        exemplo = converter_registro(self.registros[0])
        self.assertEqual(validar_exemplo(exemplo), [])
        self.assertEqual([m["role"] for m in exemplo["messages"]], ["system", "user", "assistant"])
        self.assertEqual(exemplo["messages"][1]["content"], self.registros[0]["prompt"])
        self.assertEqual(exemplo["messages"][2]["content"], self.registros[0]["reference_answer"])
        self.assertNotIn(exemplo["messages"][2]["content"], exemplo["messages"][1]["content"])
        self.assertEqual(exemplo["source_task_id"], self.registros[0]["task_id"])

    def test_adapter_conversao_completa(self) -> None:
        destino = self.diretorio / "messages_teste.jsonl"
        total = converter_arquivo(self.diretorio / "dataset.jsonl", destino)
        exemplos = [json.loads(linha) for linha in destino.read_text(encoding="utf-8").splitlines()]
        self.assertEqual(total, 1036)
        self.assertEqual(len(exemplos), 1036)
        self.assertEqual(len({e["source_task_id"] for e in exemplos}), 1036)
        self.assertTrue(all(not validar_exemplo(e) for e in exemplos))
        self.assertEqual(
            Counter(e["split"] for e in exemplos),
            Counter(item["split"] for item in self.registros),
        )

    def test_original_preservado(self) -> None:
        original = RAIZ / "data" / "v4_fase3" / "dataset.jsonl"
        if original.exists():
            digest = hashlib.sha256(original.read_bytes()).hexdigest()
            self.assertEqual(
                digest,
                "139d40d8fa8ad8ec0e295d4520d7d4af2e9e099810d9fafe76aab072b28c0bc9",
            )

    def test_reprodutibilidade(self) -> None:
        with tempfile.TemporaryDirectory() as outro:
            segundo = gerar_dataset(Path(outro) / "segunda")
            self.assertEqual(segundo["hash_dataset"], self.resultado["hash_dataset"])
            self.assertEqual(segundo["hash_messages"], self.resultado["hash_messages"])


if __name__ == "__main__":
    unittest.main()
