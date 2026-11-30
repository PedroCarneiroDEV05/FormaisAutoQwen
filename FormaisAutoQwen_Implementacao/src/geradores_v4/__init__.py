"""Gerador determinístico de AFDs da Fase 2 do FormaisAutoQwen V4.

Este pacote constroi AFDs a partir de parametros semanticos explicitos, aplica
transformacoes controladas e integra cada resultado aos verificadores da Fase 1.
Nao gera datasets definitivos, nao treina modelos e nao executa inferencia.
"""

from .builders import (
    construir,
    construir_com_proveniencia,
    construir_lista_testes_basicos,
    construir_parcial,
    pares_removiveis,
)
from .families import (
    FAMILIAS,
    Familia,
    StatusFamilia,
    familias_liberadas,
    familias_reservadas,
    obter_familia,
)
from .integration import validar_afd_gerado, validar_transformacao_gerada
from .metadata import Proveniencia, VersaoGerador
from .params import VERSAO_GERADOR, ParametrosSemanticos, validar_parametros
from .plan_check import verificar_quantitativos_plan
from .transforms import (
    aplicar_transformacao,
    criar_caso_t2b,
    descrever_transformacao,
)

__all__ = [
    "FAMILIAS",
    "Familia",
    "familias_liberadas",
    "familias_reservadas",
    "ParametrosSemanticos",
    "Proveniencia",
    "StatusFamilia",
    "VERSAO_GERADOR",
    "VersaoGerador",
    "aplicar_transformacao",
    "construir",
    "construir_com_proveniencia",
    "construir_lista_testes_basicos",
    "construir_parcial",
    "criar_caso_t2b",
    "descrever_transformacao",
    "obter_familia",
    "pares_removiveis",
    "validar_afd_gerado",
    "validar_parametros",
    "validar_transformacao_gerada",
    "verificar_quantitativos_plan",
]
