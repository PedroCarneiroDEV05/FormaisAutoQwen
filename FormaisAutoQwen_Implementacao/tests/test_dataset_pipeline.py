"""Testes automatizados do pipeline de geração, validação e divisão do dataset V3."""

from __future__ import annotations

import json
import tempfile
import unittest
from pathlib import Path

from src.dataset_generator import gerar_dataset_v3_completo
from src.dataset_validator import (
    deduplicar_exemplos,
    dividir_sem_vazamento,
    exportar_splits_jsonl,
    validar_exemplos_gerados,
    validar_schema_jsonl_dict,
    verificar_vazamento_splits,
)


class TestPipelineDatasetV3(unittest.TestCase):
    """Garante integridade simbólica, diversidade, schema JSONL e ausência de vazamento."""

    @classmethod
    def setUpClass(cls) -> None:
        cls.brutos = gerar_dataset_v3_completo(seed=42)
        cls.unicos, cls.duplicatas = deduplicar_exemplos(cls.brutos)
        cls.splits = dividir_sem_vazamento(cls.unicos, seed=42)

    def test_todas_categorias_presentes(self) -> None:
        categorias = {ex.categoria for ex in self.unicos}
        esperadas = {
            "fundamentos",
            "interpretacao",
            "construcao",
            "simulacao",
            "analise_erros",
            "validacao",
        }
        self.assertEqual(categorias, esperadas)

    def test_diversidade_estados_e_alfabetos(self) -> None:
        estados_distintos = {ex.num_estados for ex in self.unicos if ex.num_estados > 0}
        self.assertTrue({2, 3, 4, 5}.issubset(estados_distintos))

        alfabetos_distintos = {tuple(ex.alfabeto) for ex in self.unicos if ex.alfabeto}
        self.assertGreaterEqual(len(alfabetos_distintos), 4)
        self.assertIn(("0", "1"), alfabetos_distintos)
        self.assertIn(("a", "b"), alfabetos_distintos)
        self.assertIn(("x", "y"), alfabetos_distintos)

    def test_validacao_simbolica_e_sem_duplicatas(self) -> None:
        erros = validar_exemplos_gerados(self.unicos)
        self.assertEqual(erros, [])
        self.assertGreater(len(self.unicos), 200)

    def test_splits_sem_vazamento_e_com_todas_categorias_no_treino(self) -> None:
        vazamentos = verificar_vazamento_splits(self.splits)
        self.assertEqual(vazamentos, [])

        for nome in ("train", "val", "test"):
            self.assertGreater(len(self.splits[nome]), 0)

        cats_train = {ex.categoria for ex in self.splits["train"]}
        cats_test = {ex.categoria for ex in self.splits["test"]}
        self.assertEqual(len(cats_train), 6)
        self.assertEqual(len(cats_test), 6)

    def test_exportacao_jsonl_compativel_com_treino(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            pasta = Path(tmp)
            arquivos = exportar_splits_jsonl(self.splits, pasta)
            for nome, arq in arquivos.items():
                self.assertTrue(arq.is_file(), f"Arquivo ausente para split {nome}")
                linhas = arq.read_text(encoding="utf-8").splitlines()
                self.assertEqual(len(linhas), len(self.splits[nome]))
                for linha in linhas:
                    obj = json.loads(linha)
                    ok, msg = validar_schema_jsonl_dict(obj)
                    self.assertTrue(ok, msg)


if __name__ == "__main__":
    unittest.main()
