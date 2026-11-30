"""Verificadores formais independentes da Fase 1 do FormaisAutoQwen V4.

Este pacote nao depende do gerador de datasets, do modelo de linguagem nem das
respostas avaliadas. Ele valida envelopes JSON, representa AFDs de forma canonica,
simula palavras, compara autômatos e verifica pre-condicoes de transformacoes.
"""

from .equivalence import afds_equivalentes, estados_equivalentes
from .model import AFDCanonico, ErroRepresentacao, SimulacaoResultado
from .schema import carregar_schema, validar_documento, validar_schema_json
from .simulator import planejar_simulacoes, simular_palavra
from .transformations import (
    verificar_t1,
    verificar_t2a,
    verificar_t2b,
    verificar_t3,
    verificar_t4,
)
from .validator import Diagnosticos, validar_estrutura

__all__ = [
    "AFDCanonico",
    "Diagnosticos",
    "ErroRepresentacao",
    "SimulacaoResultado",
    "afds_equivalentes",
    "carregar_schema",
    "estados_equivalentes",
    "planejar_simulacoes",
    "simular_palavra",
    "validar_documento",
    "validar_estrutura",
    "validar_schema_json",
    "verificar_t1",
    "verificar_t2a",
    "verificar_t2b",
    "verificar_t3",
    "verificar_t4",
]
