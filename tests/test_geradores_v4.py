"""Testes da Fase 2: gerador deterministico de AFDs da V4.

Executar com:
    python -B -m unittest discover -s tests -p "test_geradores_v4.py" -v
"""

from __future__ import annotations

import hashlib
import itertools
import json
import sys
import unittest
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
if str(RAIZ) not in sys.path:
    sys.path.insert(0, str(RAIZ))

from src.geradores_v4 import (  # noqa: E402
    VERSAO_GERADOR,
    ParametrosSemanticos,
    aplicar_transformacao,
    construir,
    construir_com_proveniencia,
    construir_lista_testes_basicos,
    construir_parcial,
    criar_caso_t2b,
    familias_liberadas,
    familias_reservadas,
    pares_removiveis,
    validar_afd_gerado,
    validar_parametros,
    verificar_quantitativos_plan,
)
from src.verificadores_v4 import (  # noqa: E402
    AFDCanonico,
    afds_equivalentes,
    validar_estrutura,
    verificar_t1,
    verificar_t2a,
    verificar_t2b,
    verificar_t3,
    verificar_t4,
)


def aceita(afd, palavra: str) -> bool:
    return afd.simular(palavra).aceita


def parametros(family_id: str, alphabet, **valores) -> ParametrosSemanticos:
    return ParametrosSemanticos(family_id, tuple(alphabet), valores)


_AUSENTE = object()


def documento_manual(spec_id: str, claimed_language=_AUSENTE) -> dict:
    """AFD total simples com entrada externa elegivel, para testes de envelope."""
    documento = {
        "schema_version": "afd-v4-1",
        "spec_id": spec_id,
        "kind": "afd_valid",
        "convention": "total",
        "Q": ["q0", "q1"],
        "Sigma": ["0", "1"],
        "Q0": ["q0"],
        "F": ["q1"],
        "delta": [
            {"from": "q0", "symbol": "0", "to": "q0"},
            {"from": "q0", "symbol": "1", "to": "q1"},
            {"from": "q1", "symbol": "0", "to": "q0"},
            {"from": "q1", "symbol": "1", "to": "q1"},
        ],
        "epsilon_transitions": [],
        "claimed_transition_count": 4,
    }
    if claimed_language is not _AUSENTE:
        documento["claimed_language"] = claimed_language
    return documento


class TestFamiliasLiberadas(unittest.TestCase):
    def test_f01_empty(self) -> None:
        afd = construir(parametros("F01", ("a", "b"), variant="empty"))
        for palavra in ("", "a", "b", "ab", "aa"):
            self.assertFalse(aceita(afd, palavra), palavra)

    def test_f01_sigma_star(self) -> None:
        afd = construir(parametros("F01", ("a", "b"), variant="sigma_star"))
        for palavra in ("", "a", "b", "ab", "aba"):
            self.assertTrue(aceita(afd, palavra), palavra)

    def test_f01_epsilon(self) -> None:
        afd = construir(parametros("F01", ("a", "b"), variant="epsilon"))
        self.assertTrue(aceita(afd, ""))
        for palavra in ("a", "b", "aa"):
            self.assertFalse(aceita(afd, palavra))

    def test_f01_sigma_plus_unario_e_binario(self) -> None:
        for alfabeto in (("a",), ("a", "b")):
            afd = construir(parametros("F01", alfabeto, variant="sigma_plus"))
            self.assertFalse(aceita(afd, ""))
            for simbolo in alfabeto:
                self.assertTrue(aceita(afd, simbolo))

    def test_f02_modulo(self) -> None:
        afd = construir(parametros("F02", ("0", "1"), m=2, k=0))
        self.assertTrue(aceita(afd, ""))
        self.assertFalse(aceita(afd, "0"))
        self.assertTrue(aceita(afd, "00"))
        self.assertTrue(aceita(afd, "01"))
        afd3 = construir(parametros("F02", ("0", "1"), m=3, k=2))
        self.assertFalse(aceita(afd3, ""))
        self.assertTrue(aceita(afd3, "00"))
        self.assertFalse(aceita(afd3, "000"))

    def test_f04_contagem_modulo(self) -> None:
        afd = construir(parametros("F04", ("0", "1"), m=2, k=0, symbol="0"))
        self.assertTrue(aceita(afd, ""))
        self.assertTrue(aceita(afd, "1"))
        self.assertFalse(aceita(afd, "0"))
        self.assertTrue(aceita(afd, "00"))
        self.assertFalse(aceita(afd, "01"))

    def test_f05_limiares(self) -> None:
        eq = construir(parametros("F05", ("0", "1"), n=2, operator="eq", symbol="0"))
        self.assertTrue(aceita(eq, "00"))
        self.assertFalse(aceita(eq, "0"))
        self.assertFalse(aceita(eq, "000"))
        self.assertFalse(aceita(eq, "11"))
        ge = construir(parametros("F05", ("a", "b"), n=1, operator="ge", symbol="a"))
        self.assertFalse(aceita(ge, ""))
        self.assertTrue(aceita(ge, "a"))
        self.assertFalse(aceita(ge, "b"))
        self.assertTrue(aceita(ge, "ba"))
        le = construir(parametros("F05", ("0", "1"), n=2, operator="le", symbol="0"))
        self.assertTrue(aceita(le, ""))
        self.assertTrue(aceita(le, "00"))
        self.assertFalse(aceita(le, "000"))

    def test_f06_prefixo(self) -> None:
        afd = construir(parametros("F06", ("a", "b"), u="ab"))
        self.assertFalse(aceita(afd, ""))
        self.assertFalse(aceita(afd, "a"))
        self.assertTrue(aceita(afd, "ab"))
        self.assertTrue(aceita(afd, "aba"))
        self.assertFalse(aceita(afd, "aab"))
        unario = construir(parametros("F06", ("a",), u="a"))
        self.assertTrue(aceita(unario, "aa"))
        self.assertFalse(aceita(unario, ""))

    def test_f07_sufixo_termina_em_1(self) -> None:
        afd = construir(parametros("F07", ("0", "1"), u="1"))
        self.assertFalse(aceita(afd, ""))
        self.assertTrue(aceita(afd, "1"))
        self.assertTrue(aceita(afd, "01"))
        self.assertFalse(aceita(afd, "10"))
        self.assertTrue(aceita(afd, "0011"))

    def test_f07_sufixo_length3(self) -> None:
        afd = construir(parametros("F07", ("a", "b"), u="aba"))
        self.assertTrue(aceita(afd, "aba"))
        self.assertTrue(aceita(afd, "baba"))
        self.assertFalse(aceita(afd, "ab"))

    def test_f08_contem_subcadeia(self) -> None:
        afd = construir(parametros("F08", ("0", "1"), u="01"))
        self.assertTrue(aceita(afd, "01"))
        self.assertTrue(aceita(afd, "001"))
        self.assertFalse(aceita(afd, "10"))
        afd3 = construir(parametros("F08", ("a", "b"), u="aba"))
        self.assertTrue(aceita(afd3, "baba"))
        self.assertFalse(aceita(afd3, "abb"))

    def test_f09_evita_subcadeia(self) -> None:
        afd = construir(parametros("F09", ("0", "1"), u="11"))
        self.assertTrue(aceita(afd, ""))
        self.assertTrue(aceita(afd, "101"))
        self.assertFalse(aceita(afd, "11"))
        self.assertFalse(aceita(afd, "0110"))


class TestParametros(unittest.TestCase):
    def test_parametros_validos(self) -> None:
        for caso in construir_lista_testes_basicos():
            self.assertEqual(validar_parametros(caso), [])

    def test_familia_reservada_rejeitada(self) -> None:
        caso = parametros("F03", ("a", "b"), n=2, operator="le")
        self.assertTrue(validar_parametros(caso))
        with self.assertRaises(ValueError):
            construir(caso)

    def test_familia_desconhecida_rejeitada(self) -> None:
        with self.assertRaises(ValueError):
            construir(parametros("F99", ("a",), x=1))

    def test_valores_invalidos_rejeitados(self) -> None:
        casos = [
            parametros("F02", ("a",), m=4, k=0),
            parametros("F04", ("a",), m=2, k=0, symbol="b"),
            parametros("F05", ("a",), n=4, operator="eq", symbol="a"),
            parametros("F06", ("a", "b"), u="abcd"),
            parametros("F08", ("a", "b"), u="a"),
            parametros("F01", (), variant="sigma_star"),
            parametros("F01", ("a", "a"), variant="sigma_star"),
        ]
        for caso in casos:
            self.assertTrue(validar_parametros(caso), str(caso))

    def test_catalogo_reservas(self) -> None:
        self.assertEqual(len(familias_liberadas()), 8)
        self.assertEqual(len(familias_reservadas()), 4)
        self.assertEqual(
            {familia.codigo for familia in familias_reservadas()},
            {"F03", "F10", "F11", "F12"},
        )


class TestReprodutibilidade(unittest.TestCase):
    def test_geracoes_independentes_iguais(self) -> None:
        p1 = parametros("F08", ("0", "1"), u="01")
        p2 = parametros("F08", ("0", "1"), u="01")
        a1, prov1 = construir_com_proveniencia(p1)
        a2, prov2 = construir_com_proveniencia(p2)
        self.assertEqual(a1.documento_original, a2.documento_original)
        self.assertEqual(prov1.instance_id, prov2.instance_id)

    def test_ordem_da_entrada_nao_altera_resultado(self) -> None:
        p1 = parametros("F04", ("0", "1"), m=2, k=0, symbol="0")
        p2 = ParametrosSemanticos(
            "F04", ("1", "0"), {"symbol": "0", "k": 0, "m": 2}
        )
        self.assertEqual(p1.instance_id, p2.instance_id)
        self.assertEqual(construir(p1).documento_original, construir(p2).documento_original)

    def test_identificador_sha256_estavel(self) -> None:
        caso = parametros("F02", ("a", "b"), m=3, k=1)
        esperado = hashlib.sha256(caso.serializar().encode("utf-8")).hexdigest()[:16]
        self.assertEqual(caso.instance_id, f"F02_{esperado}")

    def test_serializacao_canonica(self) -> None:
        caso = parametros("F05", ("b", "a"), n=2, operator="le", symbol="a")
        self.assertEqual(
            caso.serializar(),
            json.dumps(caso.canonicos(), sort_keys=True, ensure_ascii=False, separators=(",", ":")),
        )


class TestParcialidade(unittest.TestCase):
    def test_construir_parcial_equivalente(self) -> None:
        total = construir(parametros("F01", ("a", "b"), variant="empty"))
        pares = pares_removiveis(total)
        self.assertTrue(pares)
        parcial = construir_parcial(total)
        self.assertEqual(parcial.convention, "partial_implicit_sink")
        self.assertTrue(parcial.pares_ausentes())
        equivalente, contra = afds_equivalentes(total, parcial)
        self.assertTrue(equivalente, contra)

    def test_sem_pares_removiveis(self) -> None:
        total = construir(parametros("F01", ("a", "b"), variant="sigma_plus"))
        self.assertEqual(pares_removiveis(total), [])
        with self.assertRaises(ValueError):
            construir_parcial(total)


class TestTransformacoes(unittest.TestCase):
    def test_t1(self) -> None:
        base = construir(parametros("F07", ("0", "1"), u="1"))
        depois, prov = aplicar_transformacao(base, "T1")
        self.assertTrue(verificar_t1(base, depois).valida)
        self.assertTrue(prov.verificacoes["pre_condicoes"])
        self.assertEqual(set(base.pares_ausentes()), set(depois.pares_ausentes()))
        equivalente, contra = afds_equivalentes(base, depois)
        self.assertTrue(equivalente, contra)

    def test_t2a(self) -> None:
        total = construir(parametros("F01", ("a", "b"), variant="empty"))
        parcial = construir_parcial(total)
        depois, prov = aplicar_transformacao(parcial, "T2a")
        self.assertTrue(verificar_t2a(parcial, depois).valida)
        self.assertTrue(prov.verificacoes["pre_condicoes"])
        self.assertEqual(depois.convention, "total")

    def test_t2b(self) -> None:
        base = construir(parametros("F07", ("0", "1"), u="1"))
        caso = criar_caso_t2b(base)
        self.assertEqual(caso.pares_ausentes_alcancaveis(), [])
        depois, prov = aplicar_transformacao(caso, "T2b")
        self.assertTrue(verificar_t2b(caso, depois).valida)
        self.assertTrue(prov.verificacoes["pre_condicoes"])

    def test_t3(self) -> None:
        base = construir(parametros("F02", ("a", "b"), m=2, k=0))
        depois, prov = aplicar_transformacao(base, "T3")
        self.assertTrue(verificar_t3(base, depois).valida)
        self.assertTrue(prov.verificacoes["pre_condicoes"])
        equivalente, contra = afds_equivalentes(base, depois)
        self.assertTrue(equivalente, contra)
        self.assertTrue(prov.detalhes_transformacao["estado_duplicado"])

    def test_t4(self) -> None:
        base = construir(parametros("F07", ("0", "1"), u="1"))
        depois, prov = aplicar_transformacao(base, "T4")
        self.assertTrue(verificar_t4(base, depois).valida)
        self.assertTrue(prov.verificacoes["pre_condicoes"])
        self.assertTrue(prov.detalhes_transformacao["mapa_estados"])
        self.assertTrue(prov.detalhes_transformacao["mapa_simbolos"])


class TestIntegracaoFase1(unittest.TestCase):
    def test_todos_exemplos_basicos_aprovados(self) -> None:
        for caso in construir_lista_testes_basicos():
            afd = construir(caso)
            self.assertTrue(validar_estrutura(afd).valido, caso.instance_id)
            resultados = validar_afd_gerado(afd)
            self.assertTrue(all(resultados.values()), caso.instance_id)

    def test_quantitativos_coerentes(self) -> None:
        resultado = verificar_quantitativos_plan()
        self.assertTrue(resultado.coerente, resultado.mensagens)
        self.assertEqual(resultado.calculos["total_principal"], 988)
        self.assertEqual(resultado.calculos["total_geral_condicional"], 1036)


class TestT3Corrigida(unittest.TestCase):
    """Regressoes da auditoria e cobertura completa da transformacao T3."""

    def _aplicar_valida(self, base, **opcoes):
        depois, prov = aplicar_transformacao(base, "T3", **opcoes)
        self.assertTrue(verificar_t3(base, depois).valida)
        self.assertTrue(prov.verificacoes["pre_condicoes"])
        equivalente, contra = afds_equivalentes(base, depois)
        self.assertTrue(equivalente, contra)
        return depois, prov

    def test_regressao_contraexemplo_auditoria(self) -> None:
        """O contraexemplo 'a' da auditoria deve continuar rejeitado."""
        base = construir(parametros("F02", ("a", "b"), m=2, k=0))
        self.assertFalse(aceita(base, "a"))
        depois, prov = self._aplicar_valida(base, estado="q0", simbolo="a")
        self.assertFalse(aceita(depois, "a"))
        self.assertEqual(depois.q0, base.q0)
        self.assertIn("q0", depois.F)
        self.assertEqual(
            prov.detalhes_transformacao["transicao_redirecionada"]["from"], "q1"
        )
        self.assertFalse(
            prov.detalhes_transformacao["transicao_redirecionada"]["from"] == "q0"
        )

    def test_duplicacao_estado_inicial_com_entrada_externa(self) -> None:
        base = construir(parametros("F02", ("a", "b"), m=2, k=0))
        depois, prov = self._aplicar_valida(base, estado="q0")
        self.assertEqual(prov.detalhes_transformacao["estado_duplicado"], "q0")
        self.assertEqual(prov.detalhes_transformacao["copia"], "q0_copia")
        self.assertIn("q0_copia", depois.F)
        self.assertEqual(depois.q0, "q0")
        self.assertEqual(depois.delta[("q0_copia", "a")], "q1")

    def test_self_loop_com_entrada_externa(self) -> None:
        # F07 u='1': q0 tem self-loop em '0' e entrada externa (q1,0).
        base = construir(parametros("F07", ("0", "1"), u="1"))
        depois, prov = self._aplicar_valida(base, estado="q0", simbolo="0")
        self.assertEqual(prov.detalhes_transformacao["transicao_redirecionada"], {
            "from": "q1", "symbol": "0", "to": "q0_copia",
        })
        self.assertEqual(depois.delta[("q0_copia", "0")], "q0_copia")

    def test_multiplas_entradas_e_primeira_self_loop_ignorada(self) -> None:
        # q0 possui transicao propria (q0,0) e externa (q1,0); apenas a externa
        # deve ser redirecionada.
        base = construir(parametros("F07", ("0", "1"), u="1"))
        depois, prov = self._aplicar_valida(base, estado="q0")
        redir = prov.detalhes_transformacao["transicao_redirecionada"]
        self.assertEqual((redir["from"], redir["symbol"]), ("q1", "0"))
        self.assertEqual(depois.delta[("q0", "0")], "q0")
        self.assertEqual(depois.delta[("q0", "1")], base.delta[("q0", "1")])

    def test_estado_nao_final(self) -> None:
        base = construir(parametros("F07", ("0", "1"), u="1"))
        depois, prov = self._aplicar_valida(base, estado="q0")
        self.assertEqual(prov.detalhes_transformacao["estado_duplicado"], "q0")
        self.assertNotIn("q0_copia", depois.F)
        self.assertEqual(depois.delta[("q0_copia", "0")], "q0_copia")

    def test_estado_final(self) -> None:
        base = construir(parametros("F07", ("0", "1"), u="1"))
        depois, prov = self._aplicar_valida(base, estado="q1")
        self.assertEqual(prov.detalhes_transformacao["estado_duplicado"], "q1")
        self.assertIn("q1_copia", depois.F)
        self.assertEqual(depois.delta[("q1_copia", "1")], "q1_copia")

    def test_sem_entrada_externa_e_rejeitado(self) -> None:
        base = construir(parametros("F01", ("a", "b"), variant="sigma_plus"))
        for estado in ("q0",):
            with self.assertRaises(ValueError) as contexto:
                aplicar_transformacao(base, "T3", estado=estado)
            self.assertIn("externa", str(contexto.exception))
        estrelas = construir(parametros("F01", ("a", "b"), variant="sigma_star"))
        with self.assertRaises(ValueError):
            aplicar_transformacao(estrelas, "T3", estado="q0")

    def test_preservacao_de_pares_ausentes(self) -> None:
        total = construir(parametros("F09", ("0", "1"), u="11"))
        parcial = construir_parcial(total)
        self.assertTrue(parcial.pares_ausentes())
        depois, prov = self._aplicar_valida(parcial, estado="q1")
        self.assertTrue(
            set(parcial.pares_ausentes()) <= set(depois.pares_ausentes())
        )
        copia = prov.detalhes_transformacao["copia"]
        faltas_alvo = {
            simbolo
            for simbolo in parcial.Sigma
            if ("q1", simbolo) not in parcial.delta
        }
        faltas_copia = {
            simbolo
            for simbolo in depois.Sigma
            if (copia, simbolo) not in depois.delta
        }
        self.assertEqual(faltas_copia, faltas_alvo)

    def test_determinismo(self) -> None:
        base = construir(parametros("F02", ("a", "b"), m=2, k=0))
        d1, p1 = self._aplicar_valida(base, estado="q0")
        d2, p2 = self._aplicar_valida(base, estado="q0")
        self.assertEqual(d1.documento_original, d2.documento_original)
        self.assertEqual(p1.como_documento(), p2.como_documento())

    def test_simbolo_isolado_regressao_auditoria(self) -> None:
        """T3(simbolo='0') deve encontrar (q1,0)->q0 em F07(u='1')."""
        base = construir(parametros("F07", ("0", "1"), u="1"))
        depois, prov = self._aplicar_valida(base, simbolo="0")
        self.assertEqual(
            prov.detalhes_transformacao["transicao_redirecionada"],
            {"from": "q1", "symbol": "0", "to": "q0_copia"},
        )
        self.assertEqual(prov.detalhes_transformacao["estado_duplicado"], "q0")

    def test_simbolo_isolado_valido(self) -> None:
        base = construir(parametros("F07", ("0", "1"), u="1"))
        depois, prov = self._aplicar_valida(base, simbolo="1")
        self.assertEqual(
            prov.detalhes_transformacao["transicao_redirecionada"],
            {"from": "q0", "symbol": "1", "to": "q1_copia"},
        )

    def test_estado_sem_simbolo(self) -> None:
        base = construir(parametros("F02", ("a", "b"), m=2, k=0))
        _, prov = self._aplicar_valida(base, estado="q0")
        self.assertEqual(prov.detalhes_transformacao["estado_duplicado"], "q0")

    def test_estado_e_simbolo(self) -> None:
        base = construir(parametros("F07", ("0", "1"), u="1"))
        _, prov = self._aplicar_valida(base, estado="q0", simbolo="0")
        self.assertEqual(prov.detalhes_transformacao["estado_duplicado"], "q0")
        self.assertEqual(
            prov.detalhes_transformacao["transicao_redirecionada"]["symbol"], "0"
        )

    def test_simbolo_existente_sem_entrada_externa(self) -> None:
        base = construir(parametros("F07", ("0", "1"), u="1"))
        with self.assertRaises(ValueError) as contexto:
            aplicar_transformacao(base, "T3", estado="q0", simbolo="1")
        self.assertIn("nenhuma transicao entrante externa", str(contexto.exception))

    def test_simbolo_inexistente_no_alfabeto(self) -> None:
        base = construir(parametros("F07", ("0", "1"), u="1"))
        with self.assertRaises(ValueError) as contexto:
            aplicar_transformacao(base, "T3", simbolo="z")
        self.assertIn("nenhuma transicao entrante externa", str(contexto.exception))

    def test_combinacao_de_filtros_sem_candidato(self) -> None:
        base = construir(parametros("F07", ("0", "1"), u="1"))
        with self.assertRaises(ValueError) as contexto:
            aplicar_transformacao(base, "T3", estado="q1", simbolo="0")
        mensagem = str(contexto.exception)
        self.assertIn("estado='q1'", mensagem)
        self.assertIn("simbolo='0'", mensagem)

    def test_determinismo_do_filtro_isolado(self) -> None:
        base = construir(parametros("F07", ("0", "1"), u="1"))
        d1, p1 = self._aplicar_valida(base, simbolo="0")
        d2, p2 = self._aplicar_valida(base, simbolo="0")
        self.assertEqual(d1.documento_original, d2.documento_original)
        self.assertEqual(p1.como_documento(), p2.como_documento())

    def test_ordenacao_documentada(self) -> None:
        base = construir(parametros("F07", ("0", "1"), u="1"))
        _, prov = self._aplicar_valida(base)
        self.assertIn("(origem, simbolo, destino)", prov.detalhes_transformacao["regra_selecao"])
        self.assertEqual(prov.detalhes_transformacao["estado_duplicado"], "q1")


class TestProvenienciaClaimedLanguage(unittest.TestCase):
    def _proveniencia_de(self, claimed_language=_AUSENTE):
        afd = AFDCanonico.from_documento(documento_manual("SEM_LINGUAGEM", claimed_language))
        _, prov = aplicar_transformacao(afd, "T3")
        return prov

    def test_campo_ausente(self) -> None:
        prov = self._proveniencia_de()
        self.assertEqual(prov.family_id, "SEM_LINGUAGEM")
        self.assertEqual(dict(prov.parametros), {})

    def test_campo_null(self) -> None:
        prov = self._proveniencia_de(None)
        self.assertEqual(prov.family_id, "SEM_LINGUAGEM")
        self.assertEqual(dict(prov.parametros), {})

    def test_campo_objeto_valido(self) -> None:
        prov = self._proveniencia_de(
            {"family_id": "F07", "params": {"u": "1"}}
        )
        self.assertEqual(prov.family_id, "F07")
        self.assertEqual(dict(prov.parametros), {"u": "1"})

    def test_versao_na_proveniencia_de_documento_manual(self) -> None:
        prov = self._proveniencia_de(None)
        self.assertEqual(prov.gerador, VERSAO_GERADOR)


class TestVersaoGerador(unittest.TestCase):
    def test_constante_publica_e_valor(self) -> None:
        self.assertIsInstance(VERSAO_GERADOR, str)
        self.assertEqual(VERSAO_GERADOR, "gerador-v4-2")

    def test_proveniencia_usa_constante(self) -> None:
        caso = parametros("F06", ("a", "b"), u="ab")
        _, prov = construir_com_proveniencia(caso)
        self.assertEqual(prov.gerador, VERSAO_GERADOR)


class TestPredicadosSemanticosIndependentes(unittest.TestCase):
    """Verificacao finita com predicados independentes dos construtores.

    Limites: comprimento 6 para alfabetos binarios e 12 para unarios.
    Trata-se de verificacao finita complementar, nao prova para comprimento
    arbitrario.
    """

    LIMITE_BINARIO = 6
    LIMITE_UNARIO = 12

    @staticmethod
    def _esperado(caso: ParametrosSemanticos, palavra: str) -> bool:
        familia = caso.family_id
        v = caso.values
        if familia == "F01":
            return {
                "empty": False,
                "sigma_star": True,
                "epsilon": palavra == "",
                "sigma_plus": palavra != "",
            }[v["variant"]]
        if familia == "F02":
            return len(palavra) % v["m"] == v["k"]
        if familia == "F04":
            return palavra.count(v["symbol"]) % v["m"] == v["k"]
        if familia == "F05":
            contagem = palavra.count(v["symbol"])
            return {
                "eq": contagem == v["n"],
                "ge": contagem >= v["n"],
                "le": contagem <= v["n"],
            }[v["operator"]]
        if familia == "F06":
            return palavra.startswith(v["u"])
        if familia == "F07":
            return palavra.endswith(v["u"])
        if familia == "F08":
            return v["u"] in palavra
        if familia == "F09":
            return v["u"] not in palavra
        raise AssertionError(familia)

    @classmethod
    def _casos(cls) -> list[ParametrosSemanticos]:
        return [
            parametros("F01", ("a", "b"), variant="empty"),
            parametros("F01", ("a",), variant="empty"),
            parametros("F01", ("a", "b"), variant="sigma_star"),
            parametros("F01", ("a",), variant="sigma_star"),
            parametros("F01", ("a", "b"), variant="epsilon"),
            parametros("F01", ("a",), variant="epsilon"),
            parametros("F01", ("a", "b"), variant="sigma_plus"),
            parametros("F01", ("a",), variant="sigma_plus"),
            parametros("F02", ("0", "1"), m=2, k=0),
            parametros("F02", ("0", "1"), m=2, k=1),
            parametros("F02", ("0", "1"), m=3, k=0),
            parametros("F02", ("0", "1"), m=3, k=1),
            parametros("F02", ("0", "1"), m=3, k=2),
            parametros("F02", ("a",), m=2, k=1),
            parametros("F04", ("0", "1"), m=2, k=0, symbol="0"),
            parametros("F04", ("0", "1"), m=2, k=1, symbol="1"),
            parametros("F04", ("a", "b"), m=3, k=2, symbol="a"),
            parametros("F05", ("0", "1"), n=1, operator="eq", symbol="0"),
            parametros("F05", ("0", "1"), n=2, operator="eq", symbol="0"),
            parametros("F05", ("0", "1"), n=3, operator="ge", symbol="0"),
            parametros("F05", ("0", "1"), n=1, operator="ge", symbol="0"),
            parametros("F05", ("0", "1"), n=2, operator="le", symbol="0"),
            parametros("F05", ("a", "b"), n=3, operator="le", symbol="a"),
            parametros("F06", ("a", "b"), u="a"),
            parametros("F06", ("a", "b"), u="ab"),
            parametros("F06", ("a", "b"), u="aba"),
            parametros("F06", ("a",), u="aa"),
            parametros("F07", ("0", "1"), u="1"),
            parametros("F07", ("a", "b"), u="aa"),
            parametros("F07", ("a", "b"), u="ab"),
            parametros("F07", ("a", "b"), u="aba"),
            parametros("F08", ("0", "1"), u="01"),
            parametros("F08", ("a", "b"), u="aa"),
            parametros("F08", ("a", "b"), u="ab"),
            parametros("F08", ("a", "b"), u="aba"),
            parametros("F08", ("a", "b"), u="abb"),
            parametros("F08", ("a",), u="aa"),
            parametros("F08", ("a",), u="aaa"),
            parametros("F09", ("0", "1"), u="11"),
            parametros("F09", ("a", "b"), u="aa"),
            parametros("F09", ("a", "b"), u="ab"),
            parametros("F09", ("a", "b"), u="aba"),
            parametros("F09", ("a",), u="aa"),
            parametros("F09", ("a",), u="aaa"),
        ]

    def test_todas_familias_por_enumeration_finita(self) -> None:
        for caso in self._casos():
            afd = construir(caso)
            limite = (
                self.LIMITE_UNARIO
                if len(caso.alphabet) == 1
                else self.LIMITE_BINARIO
            )
            simbolos = tuple(sorted(caso.alphabet))
            for tamanho in range(limite + 1):
                for combinacao in itertools.product(simbolos, repeat=tamanho):
                    palavra = "".join(combinacao)
                    obtido = afd.simular(palavra).aceita
                    esperado = self._esperado(caso, palavra)
                    self.assertEqual(
                        obtido,
                        esperado,
                        f"{caso.family_id} {caso.values} {caso.alphabet} {palavra!r}",
                    )


class TestNormalizacaoIntegracao(unittest.TestCase):
    def test_normalizacao_explicita_sem_mutar_original(self) -> None:
        total = construir(parametros("F01", ("a", "b"), variant="empty"))
        parcial = construir_parcial(total)
        resultados = validar_afd_gerado(parcial)
        self.assertTrue(resultados["normalizacao_total"])
        self.assertEqual(parcial.convention, "partial_implicit_sink")
        self.assertTrue(validar_afd_gerado(total)["normalizacao_total"])


if __name__ == "__main__":
    unittest.main()
