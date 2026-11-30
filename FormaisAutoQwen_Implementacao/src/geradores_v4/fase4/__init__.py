"""Preparação estática do pipeline de treinamento V4.

Nenhum módulo desta pacote carrega modelo, executa treinamento ou inferência.
"""

from .config import carregar_config, validar_config
from .data_pipeline import construir_exemplo, escrever_split, estatisticas, carregar_registros
from .preflight import executar_preflight

__all__ = [
    "carregar_config",
    "validar_config",
    "carregar_registros",
    "construir_exemplo",
    "escrever_split",
    "estatisticas",
    "executar_preflight",
]
