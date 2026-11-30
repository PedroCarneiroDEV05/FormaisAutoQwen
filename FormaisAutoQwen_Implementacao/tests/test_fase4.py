"""Testes estáticos da preparação V4 — sem modelo e sem treinamento."""

from __future__ import annotations

import hashlib
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
if str(RAIZ) not in sys.path:
    sys.path.insert(0, str(RAIZ))

from src.geradores_v4.fase4.config import carregar_config, validar_config  # noqa: E402
from src.geradores_v4.fase4.data_pipeline import (  # noqa: E402
    carregar_registros,
    construir_exemplo,
    estatisticas,
)
from src.geradores_v4.fase4.preflight import executar_preflight  # noqa: E402

MENSAGES = RAIZ / "data" / "v4_fase3_corrigida" / "messages.jsonl"
HASH_OFICIAL = "24a6e70c1785c27705071fc8c6c35121721b73a4be66f5091e9e57c7089de7db"


class TestConfiguracaoV4(unittest.TestCase):
    def test_configs_validas(self) -> None:
        training = carregar_config("configs/training_v4_config.json")
        lora = carregar_config("configs/lora_v4_config.json")
        self.assertEqual(validar_config(training, lora), [])

    def test_config_rejeita_teste_como_valido(self) -> None:
        training = carregar_config("configs/training_v4_config.json")
        lora = carregar_config("configs/lora_v4_config.json")
        training["allowed_splits"] = ["train", "test_structural"]
        self.assertTrue(validar_config(training, lora))

    def test_avaliacao_planejada_sem_execucao(self) -> None:
        avaliacao = carregar_config("configs/avaliacao_v4_config.json")
        self.assertIn("NAO EXECUTADA", avaliacao["status"])
        self.assertIn("test_structural", avaliacao["conjuntos"])
        self.assertIn("test_conceptual", avaliacao["conjuntos"])


class TestPipelineV4(unittest.TestCase):
    def test_hash_oficial_preservado(self) -> None:
        self.assertEqual(hashlib.sha256(MENSAGES.read_bytes()).hexdigest(), HASH_OFICIAL)

    def test_carregamento_seguro(self) -> None:
        com_teste = carregar_registros(MENSAGES, permitidos=None)
        self.assertEqual(
            {item["split"] for item in com_teste},
            {"train", "validation", "test_structural", "test_conceptual"},
        )
        seguros = carregar_registros(MENSAGES, permitidos=("train", "validation"), strict=False)
        self.assertEqual(len(seguros), 568)
        self.assertTrue(all(item["split"] in {"train", "validation"} for item in seguros))
        with self.assertRaises(RuntimeError):
            carregar_registros(MENSAGES)

    def test_exemplos_e_mascara(self) -> None:
        registros = carregar_registros(MENSAGES, permitidos=("train", "validation"), strict=False)
        exemplos = [construir_exemplo(item) for item in registros]
        self.assertEqual(len(exemplos), 568)
        for exemplo in exemplos:
            self.assertEqual([m["role"] for m in exemplo["messages"]], ["system", "user", "assistant"])
            self.assertTrue(exemplo["target_text"].strip())
            self.assertNotIn(exemplo["target_text"], exemplo["prompt_text"])
            self.assertEqual(exemplo["labels_plan"]["train_on_roles"], ["assistant"])
            self.assertEqual(exemplo["labels_plan"]["mask_roles"], ["system", "user"])
            self.assertEqual(exemplo["labels_plan"]["mask_value"], -100)
        self.assertEqual([e["task_id"] for e in exemplos], sorted(e["task_id"] for e in exemplos))
        stats = estatisticas(exemplos)
        self.assertEqual(stats["por_split"], {"train": 384, "validation": 184})

    def test_preflight_aprovado(self) -> None:
        relatorio = executar_preflight(MENSAGES)
        self.assertTrue(relatorio["aprovado"], relatorio["erros"])
        self.assertEqual(relatorio["contagens"], {"train": 384, "validation": 184})
        self.assertTrue(relatorio["checagens"]["loader_rejeita_teste"])
        self.assertTrue(relatorio["checagens"]["hash_dataset_oficial"])
        self.assertTrue(relatorio["checagens"]["sem_splits_de_teste"])


class TestScriptPreparacao(unittest.TestCase):
    def test_script_deterministico(self) -> None:
        with tempfile.TemporaryDirectory() as primeiro, tempfile.TemporaryDirectory() as segundo:
            saidas = []
            for destino in (Path(primeiro) / "a", Path(segundo) / "b"):
                resultado = subprocess.run(
                    [sys.executable, "-B", "scripts/preparar_treinamento_v4.py", "--saida", str(destino)],
                    cwd=RAIZ,
                    capture_output=True,
                    text=True,
                    check=True,
                )
                saidas.append(json.loads(resultado.stdout.strip().splitlines()[-1]))
            self.assertEqual(saidas[0]["train"], 384)
            self.assertEqual(saidas[0]["validation"], 184)
            self.assertEqual(saidas[0]["hashes"], saidas[1]["hashes"])

    def test_notebook_nao_executa_treinamento(self) -> None:
        nb = json.loads((RAIZ / "notebooks" / "FormaisAutoQwen_V4_Treinamento.ipynb").read_text(encoding="utf-8"))
        fontes = "\n".join("".join(cell.get("source", [])) for cell in nb["cells"])
        self.assertIn("EXECUTAR_TREINAMENTO = False", fontes)
        self.assertNotIn("v3_corrigida/test.jsonl", fontes)
        self.assertTrue(all(cell.get("execution_count") is None for cell in nb["cells"] if cell["cell_type"] == "code"))


if __name__ == "__main__":
    unittest.main()
