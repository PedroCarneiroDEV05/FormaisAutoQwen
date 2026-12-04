"""Testes automatizados para o dataset FormaisAutoQwen V3 Corrigido."""

from __future__ import annotations

import json
import sys
import tempfile
import unittest
from collections import Counter
from pathlib import Path

RAIZ_IMPLEMENTACAO = Path(__file__).resolve().parent.parent
if str(RAIZ_IMPLEMENTACAO) not in sys.path:
    sys.path.insert(0, str(RAIZ_IMPLEMENTACAO))

from src.dataset_generator_v2 import gerar_dataset_v3_corrigido
from src.dataset_validator_v2 import (
    CATEGORIAS_VALIDAS,
    deduplicar,
    dividir_sem_vazamento_v2,
    validar_schema,
    verificar_sem_nome_vazamento,
    verificar_sem_vazamento_estrutural,
)


class TestDatasetV3Corrigida(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        brutos = gerar_dataset_v3_corrigido(semente=42)
        cls.exemplos = [ex.to_jsonl_dict() for ex in brutos]
        cls.unicos, cls.dup_removidas = deduplicar(cls.exemplos)
        cls.train, cls.val, cls.test = dividir_sem_vazamento_v2(
            cls.unicos, proporcoes=(0.80, 0.10, 0.10), semente=42, garantir_categorias=True
        )

    def test_sem_duplicatas_e_schema_valido(self) -> None:
        self.assertEqual(self.dup_removidas, 0)
        problemas = validar_schema(self.unicos)
        self.assertEqual(problemas, [], f"Problemas de schema encontrados: {problemas}")

    def test_sem_vazamento_de_nomes_nos_prompts(self) -> None:
        vazamentos = verificar_sem_nome_vazamento(self.unicos)
        self.assertEqual(vazamentos, [], f"Vazamentos de nome encontrados: {vazamentos}")
        for ex in self.unicos:
            user_msgs = [m["content"] for m in ex["messages"] if m["role"] == "user"]
            for txt in user_msgs:
                self.assertNotIn("_candidato_errado", txt)

    def test_sem_sobreposicao_estrutural_entre_splits(self) -> None:
        sobreposicoes = verificar_sem_vazamento_estrutural(self.train, self.val, self.test)
        for par, fams in sobreposicoes.items():
            self.assertEqual(fams, [], f"Sobreposição estrutural em {par}: {fams}")
        # Garantir proporção saudável de treino e todas as categorias no treino
        self.assertGreaterEqual(len(self.train), int(0.70 * len(self.unicos)))
        cats_train = {ex["categoria"] for ex in self.train}
        self.assertEqual(cats_train, CATEGORIAS_VALIDAS)

    def test_todas_categorias_presentes_e_fundamentos_na_meta(self) -> None:
        dist = Counter(ex["categoria"] for ex in self.unicos)
        self.assertEqual(set(dist.keys()), CATEGORIAS_VALIDAS)
        pct_fund = 100.0 * dist["fundamentos"] / len(self.unicos)
        self.assertGreaterEqual(pct_fund, 10.0, f"Fundamentos abaixo de 10%: {pct_fund:.2f}%")
        self.assertLessEqual(pct_fund, 20.0, f"Fundamentos acima de 20%: {pct_fund:.2f}%")

    def test_cobertura_erros_e_didatica_tutor(self) -> None:
        erros_ex = [ex for ex in self.unicos if ex["categoria"] == "analise_erros"]
        tipos = {ex.get("metadados", {}).get("tipo_erro") for ex in erros_ex}
        esperados = {
            "NAO_DETERMINISMO",
            "AFD_INCOMPLETO",
            "ESTADO_INICIAL_FORA_DE_Q",
            "TRANSICAO_ORIGEM_INVALIDA",
            "TRANSICAO_DESTINO_INVALIDO",
            "SEM_ESTADOS_FINAIS",
            "ESTADOS_FINAIS_FORA_DE_Q",
        }
        self.assertTrue(esperados.issubset(tipos), f"Tipos de erro faltantes: {esperados - tipos}")

        # Verificar linguagem didática nos exemplos com erro
        for ex in erros_ex:
            if ex.get("metadados", {}).get("tipo_erro") == "NENHUM":
                continue
            resp = ex["messages"][-1]["content"]
            self.assertIn("Problema identificado", resp)
            self.assertIn("Como corrigir", resp)
            self.assertIn("Definição corrigida", resp)

    def test_validacao_tem_positivos_e_negativos_com_contraexemplo(self) -> None:
        val_ex = [ex for ex in self.unicos if ex["categoria"] == "validacao"]
        positivos = [ex for ex in val_ex if ex.get("metadados", {}).get("positivo") is True]
        negativos = [ex for ex in val_ex if ex.get("metadados", {}).get("positivo") is False]
        self.assertGreater(len(positivos), 0)
        self.assertEqual(len(positivos), len(negativos))
        for ex in negativos:
            resp = ex["messages"][-1]["content"]
            self.assertTrue(
                "Contraexemplo" in resp or "Divergência na transição" in resp,
                "Exemplo negativo de validação sem contraexemplo/divergência.",
            )


if __name__ == "__main__":
    unittest.main()
