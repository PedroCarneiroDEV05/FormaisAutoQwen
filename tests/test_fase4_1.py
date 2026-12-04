"""Testes locais da Fase 4.1 — estrutura e proteções do preflight empírico."""

from __future__ import annotations

import hashlib
import json
import unittest
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
NOTEBOOK = RAIZ / "notebooks" / "FormaisAutoQwen_V4_Treinamento.ipynb"


def _notebook() -> dict:
    return json.loads(NOTEBOOK.read_text(encoding="utf-8"))


def _codigo(nb: dict) -> list[str]:
    return ["".join(cell.get("source", [])) for cell in nb["cells"] if cell["cell_type"] == "code"]


def _markdown(nb: dict) -> list[str]:
    return ["".join(cell.get("source", [])) for cell in nb["cells"] if cell["cell_type"] == "markdown"]


class TestFase41Notebook(unittest.TestCase):
    def test_notebook_valido(self) -> None:
        nb = _notebook()
        self.assertEqual(nb["nbformat"], 4)
        self.assertGreaterEqual(len(nb["cells"]), 20)
        for cell in nb["cells"]:
            if cell["cell_type"] == "code":
                self.assertIsNone(cell.get("execution_count"))
                self.assertEqual(cell.get("outputs"), [])

    def test_etapa_fase41_presente(self) -> None:
        nb = _notebook()
        texto_md = "\n".join(_markdown(nb))
        texto_code = "\n".join(_codigo(nb))
        self.assertIn("FASE 4.1 — PREFLIGHT EMPÍRICO", texto_md)
        self.assertIn("EXECUTAR_PREFLIGHT_EMPIRICO = False", texto_code)
        self.assertIn("BAIXAR_TOKENIZER = False", texto_code)
        self.assertIn("MONTAR_DRIVE = False", texto_code)
        self.assertIn("PREFLIGHT_RESULTADO", texto_code)

    def test_treinamento_desabilitado(self) -> None:
        nb = _notebook()
        texto = "\n".join(_codigo(nb))
        self.assertIn("EXECUTAR_TREINAMENTO = False", texto)
        self.assertLess(texto.index("EXECUTAR_TREINAMENTO = False"), texto.index("if EXECUTAR_TREINAMENTO:"))
        self.assertIn("raise RuntimeError", texto)

    def test_splits_de_teste_protegidos(self) -> None:
        nb = _notebook()
        texto = "\n".join(_codigo(nb))
        self.assertNotIn("v3_corrigida/test.jsonl", texto)
        self.assertNotIn("permitidos=None", texto)
        # Carregamento estanque exclusivo dos splits fisicamente separados
        self.assertIn("carregar_jsonl_estanque", texto)
        self.assertIn("'data' / 'v4_fase4_preparado' / 'train.jsonl'", texto)
        self.assertIn("'data' / 'v4_fase4_preparado' / 'validation.jsonl'", texto)
        self.assertIn("treino_exemplos = carregar_jsonl_estanque(CAMINHO_TREINO)", texto)
        self.assertIn("validacao_exemplos = carregar_jsonl_estanque(CAMINHO_VALIDACAO)", texto)
        # Nenhuma referencia operacional aos splits de teste no notebook de treinamento
        sem_tupla = texto.replace("('test_structural', 'test_conceptual')", "")
        self.assertNotIn("test_structural", sem_tupla)
        self.assertNotIn("test_conceptual", sem_tupla)
        # Separacao fisica em disco: apenas train/validation e sem vazamento de splits de teste
        dir_prep = RAIZ / "data" / "v4_fase4_preparado"
        self.assertEqual(list(dir_prep.glob("test*.jsonl")), [])
        for nome, split_esperado in (("train.jsonl", "train"), ("validation.jsonl", "validation")):
            splits_encontrados = {
                json.loads(ln).get("split")
                for ln in (dir_prep / nome).read_text(encoding="utf-8").splitlines()
                if ln.strip()
            }
            self.assertEqual(splits_encontrados, {split_esperado})

    def test_verificacoes_empiricas_presentes(self) -> None:
        texto = "\n".join(_codigo(_notebook()))
        for trecho in (
            "nvidia-smi",
            "AutoTokenizer.from_pretrained('Qwen/Qwen3-0.6B'",
            "enable_thinking=thinking",
            "labels = [-100] * len(ids_prefixo)",
            "np.percentile",
            "inspect.signature(SFTConfig.__init__)",
            "assistant_only_loss",
        ):
            self.assertIn(trecho, texto)

    def test_documento_complementar(self) -> None:
        texto = (RAIZ / "docs" / "preflight_empirico_v4.md").read_text(encoding="utf-8")
        self.assertIn("O que não é validado", texto)
        self.assertIn("Resultados necessários para aprovar o treinamento", texto)
        self.assertIn("Nenhuma célula chama `permitidos=None`", texto)


class TestPreservacaoDatasets(unittest.TestCase):
    def test_hashes_oficiais(self) -> None:
        esperado = {
            "data/v4_fase3_corrigida/messages.jsonl": "24a6e70c1785c27705071fc8c6c35121721b73a4be66f5091e9e57c7089de7db",
            "data/v4_fase3_corrigida/manifest.json": "4a387ec45ab2f2576507d1cebafac4bace6dc22ef15713e420c0a067cf42d7c2",
            "data/v4_fase3/dataset.jsonl": "139d40d8fa8ad8ec0e295d4520d7d4af2e9e099810d9fafe76aab072b28c0bc9",
        }
        for relativo, digest in esperado.items():
            self.assertEqual(hashlib.sha256((RAIZ / relativo).read_bytes()).hexdigest(), digest)


if __name__ == "__main__":
    unittest.main()
