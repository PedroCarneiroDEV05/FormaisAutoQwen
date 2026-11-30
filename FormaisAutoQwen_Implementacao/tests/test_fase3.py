"""Testes integrados da Fase 3 V4.

Executar com:
    python -B -m unittest tests.test_fase3 -v
"""

from __future__ import annotations

import json
import sys
import tempfile
import unittest
from collections import Counter
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
if str(RAIZ) not in sys.path:
    sys.path.insert(0, str(RAIZ))

from src.geradores_v4.fase3.auditoria import auditar_dataset  # noqa: E402
from src.geradores_v4.fase3.catalogos import (  # noqa: E402
    catalogo_conceituais,
    catalogo_instancias,
    catalogo_realizacoes,
    mapa_splits_fundamentos,
)
from src.geradores_v4.fase3.dataset import gerar_dataset  # noqa: E402
from src.geradores_v4.fase3.esquema import validar_registro, validar_registros  # noqa: E402
from src.geradores_v4.fase3.tarefas import TIPOS_ERRO  # noqa: E402
from src.geradores_v4.plan_check import verificar_quantitativos_plan  # noqa: E402
from src.verificadores_v4 import validar_estrutura  # noqa: E402


def _registros() -> list[dict]:
    instancias = catalogo_instancias()
    realizacoes = catalogo_realizacoes()
    from src.geradores_v4.fase3.tarefas import (
        tarefas_compostas,
        tarefas_conceituais,
        tarefas_eq,
        tarefas_erros,
        tarefas_fundamentos,
        tarefas_regulares,
    )

    registros: list[dict] = []
    registros.extend(tarefas_regulares(realizacoes["regular"]))
    registros.extend(tarefas_eq(realizacoes["eq"]))
    registros.extend(tarefas_conceituais(instancias["conceitual"]))
    registros.extend(tarefas_fundamentos())
    erros, _ = tarefas_erros(realizacoes["regular"], realizacoes["aux_erro"])
    registros.extend(erros)
    registros.extend(tarefas_compostas(realizacoes["regular"]))
    return sorted(registros, key=lambda item: item["task_id"])


class TestCatalogosFase3(unittest.TestCase):
    def test_instancias_deterministicas(self) -> None:
        primeiro = catalogo_instancias()
        segundo = catalogo_instancias()
        self.assertEqual(primeiro, segundo)
        self.assertEqual(len(primeiro["regular"]), 96)
        self.assertEqual(len(primeiro["eq_parent"]), 8)
        self.assertEqual(len(primeiro["conceitual"]), 24)
        todos = primeiro["regular"] + primeiro["eq_parent"] + primeiro["conceitual"]
        self.assertEqual(len({item.instance_id for item in todos}), 128)

    def test_realizacoes_validas(self) -> None:
        found = catalogo_realizacoes()
        self.assertEqual(len(found["regular"]), 96)
        self.assertEqual(len(found["eq"]), 16)
        self.assertEqual(len(found["aux_erro"]), 8)
        for item in found["regular"] + found["eq"] + found["aux_erro"]:
            self.assertTrue(validar_estrutura(item.afd).valido, item.realization_id)
            self.assertTrue(item.realization_id)
            self.assertTrue(item.source_ids)

    def test_pares_eq_equivalentes(self) -> None:
        found = catalogo_realizacoes()["eq"]
        pares: dict[str, list] = {}
        for item in found:
            pares.setdefault(item.instance_id, []).append(item)
        self.assertEqual(len(pares), 8)
        for instance_id, membros in pares.items():
            self.assertEqual(len(membros), 2, instance_id)
            primeiro, segundo = sorted(membros, key=lambda item: item.realization_id)
            equivalente, contra = primeiro.afd.equivale_a(segundo.afd)
            self.assertTrue(equivalente, f"{instance_id}: {contra!r}")

    def test_reservadas_sem_construtor(self) -> None:
        from src.geradores_v4.families import familias_reservadas
        from src.geradores_v4.builders import _CONSTRUTORES
        self.assertEqual(
            {familia.codigo for familia in familias_reservadas()},
            {"F03", "F10", "F11", "F12"},
        )
        self.assertFalse(set(_CONSTRUTORES) & {"F03", "F10", "F11", "F12"})


class TestTarefasFase3(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.registros = _registros()

    def test_quantitativos_por_categoria(self) -> None:
        contagem = Counter(item["task_category"] for item in self.registros)
        self.assertEqual(contagem["regular_com_afd"], 576)
        self.assertEqual(contagem["EQ"], 8)
        self.assertEqual(contagem["conceitual_sem_afd"], 144)
        self.assertEqual(contagem["fundamento"], 92)
        self.assertEqual(contagem["composta"], 48)
        self.assertEqual(contagem["portador_erro"], 168)
        self.assertEqual(len(self.registros), 1036)

    def test_seis_tarefas_por_realizacao(self) -> None:
        grupos: dict[str, set[str]] = {}
        for item in self.registros:
            if item["task_category"] == "regular_com_afd":
                grupos.setdefault(item["realization_id"], set()).add(item["task_code"])
        self.assertEqual(len(grupos), 96)
        self.assertTrue(
            all(codigos == {"INTERPRETACAO", "CONSTRUCAO", "S1", "S2", "S3", "VALIDACAO"}
                for codigos in grupos.values())
        )

    def test_respostas_simulacao_verificaveis(self) -> None:
        from src.verificadores_v4 import AFDCanonico
        simulacoes = [item for item in self.registros if item["task_code"] in {"S1", "S2", "S3"}]
        self.assertEqual(len(simulacoes), 288)
        for item in simulacoes:
            afd = AFDCanonico.from_documento(item["metadata"]["afd"])
            documento = item["prompt"].split("palavra ")[1].split("'")[1]
            esperado = "ACEITA" if afd.simular(documento).aceita else "REJEITADA"
            self.assertIn(esperado, item["reference_answer"], item["task_id"])

    def test_conceituais_sem_afd(self) -> None:
        conceituais = [item for item in self.registros if item["task_category"] == "conceitual_sem_afd"]
        self.assertEqual(len(conceituais), 144)
        for item in conceituais:
            self.assertIsNone(item["realization_id"])
            self.assertTrue(item["metadata"]["sem_afd"])
            self.assertNotIn("afd", item["metadata"])

    def test_fundamentos_preservados(self) -> None:
        fundamentos = [item for item in self.registros if item["task_category"] == "fundamento"]
        ids = {item["instance_id"] for item in fundamentos}
        self.assertEqual(len(ids), 23)
        self.assertNotIn("FND22", ids)
        self.assertEqual(len({item["task_id"] for item in fundamentos}), 92)
        self.assertEqual(mapa_splits_fundamentos()["FND24"], "test_conceptual")

    def test_erros_diagnosticaveis(self) -> None:
        erros = [item for item in self.registros if item["task_category"] == "portador_erro"]
        self.assertEqual(len(erros), 168)
        codigos = {item["metadata"]["erro_codigo"] for item in erros}
        self.assertEqual(codigos, {item["codigo"] for item in TIPOS_ERRO})
        for item in erros:
            documento = item["metadata"]["documento_invalido"]
            diagnosticos = validar_estrutura(documento)
            self.assertIn(item["metadata"]["erro_codigo"], diagnosticos.codigos())
            self.assertTrue(validar_estrutura(item["metadata"]["documento_corrigido"]).valido)

    def test_compostos_sem_f12(self) -> None:
        compostos = [item for item in self.registros if item["task_category"] == "composta"]
        self.assertEqual(len(compostos), 48)
        for item in compostos:
            self.assertEqual(item["metadata"]["operacao"], "comparacao_semantica_sem_afd")
            self.assertIsNone(item["realization_id"])
            self.assertTrue(item["metadata"]["sem_f12"])


class TestContratoEAuditoria(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.registros = _registros()

    def test_schema_valido(self) -> None:
        self.assertEqual(validar_registros(self.registros), [])

    def test_schema_rejeita_registro_invalido(self) -> None:
        registro = dict(self.registros[0])
        registro["task_category"] = "categoria_inexistente"
        self.assertTrue(validar_registro(registro))
        registro = dict(self.registros[0])
        del registro["prompt"]
        self.assertTrue(validar_registro(registro))

    def test_auditoria_aprovada(self) -> None:
        resultado = auditar_dataset(self.registros, k=0)
        self.assertTrue(resultado["coerente"], resultado["erros"])
        self.assertEqual(resultado["total_principal"], 988)
        self.assertEqual(resultado["total_geral"], 1036)

    def test_auditoria_detecta_duplicata(self) -> None:
        registros = list(self.registros) + [dict(self.registros[0])]
        resultado = auditar_dataset(registros, k=0)
        self.assertFalse(resultado["coerente"])
        self.assertTrue(any("task_id duplicado" in erro for erro in resultado["erros"]))

    def test_ids_e_prompts_unicos(self) -> None:
        self.assertEqual(len({item["task_id"] for item in self.registros}), len(self.registros))
        self.assertEqual(len({item["prompt"] for item in self.registros}), len(self.registros))

    def test_splits_por_categoria(self) -> None:
        contagem = Counter((item["task_category"], item["split"]) for item in self.registros)
        self.assertEqual(contagem[("regular_com_afd", "train")], 240)
        self.assertEqual(contagem[("regular_com_afd", "validation")], 144)
        self.assertEqual(contagem[("regular_com_afd", "test_structural")], 192)
        self.assertEqual(contagem[("EQ", "test_structural")], 8)
        self.assertEqual(contagem[("fundamento", "test_conceptual")], 12)
        self.assertEqual(contagem[("composta", "test_structural")], 48)

    def test_sem_vazamento_de_realizacao(self) -> None:
        grupos: dict[str, set[str]] = {}
        for item in self.registros:
            if item["task_category"] == "regular_com_afd":
                grupos.setdefault(item["realization_id"], set()).add(item["split"])
        self.assertTrue(all(len(splits) == 1 for splits in grupos.values()))

    def test_plan_check_atualizado(self) -> None:
        resultado = verificar_quantitativos_plan()
        self.assertTrue(resultado.coerente, resultado.mensagens)
        self.assertEqual(resultado.calculos["realizacoes_regulares"], 96)
        self.assertEqual(resultado.calculos["realizacoes"], 112)
        self.assertEqual(resultado.calculos["tarefas_fundamentos"], 92)
        self.assertEqual(resultado.calculos["total_principal"], 988)
        self.assertEqual(resultado.calculos["total_geral_condicional"], 1036)


class TestReprodutibilidade(unittest.TestCase):
    def test_geracao_deterministica(self) -> None:
        with tempfile.TemporaryDirectory() as primeiro, tempfile.TemporaryDirectory() as segundo:
            a = gerar_dataset(Path(primeiro) / "a")
            b = gerar_dataset(Path(segundo) / "b")
            self.assertEqual(a["hash_dataset"], b["hash_dataset"])
            self.assertEqual(a["total_tarefas"], 1036)
            self.assertEqual(a["k"], 0)
            manifesto = json.loads((Path(primeiro) / "a" / "manifest.json").read_text(encoding="utf-8"))
            self.assertTrue(manifesto["auditoria"]["coerente"])
            self.assertNotIn("FND22", json.dumps(manifesto["splits"]["fundamentos"]))


if __name__ == "__main__":
    unittest.main()
