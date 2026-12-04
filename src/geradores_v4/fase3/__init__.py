"""Fase 3 do FormaisAutoQwen V4: catalogos, tarefas, dataset e auditoria.

Este pacote nao altera as Fases 1 e 2. Reaproveita seus verificadores,
construtores, transformacoes e metadados.
"""

from .catalogos import (
    InstanciaCatalogo,
    Realizacao,
    catalogo_conceituais,
    catalogo_instancias,
    catalogo_realizacoes,
    mapa_splits_fundamentos,
    mapa_splits_realizacoes,
)
from .esquema import validar_registro
from .auditoria import auditar_dataset

__all__ = [
    "InstanciaCatalogo",
    "Realizacao",
    "catalogo_conceituais",
    "catalogo_instancias",
    "catalogo_realizacoes",
    "mapa_splits_fundamentos",
    "mapa_splits_realizacoes",
    "validar_registro",
    "auditar_dataset",
]
