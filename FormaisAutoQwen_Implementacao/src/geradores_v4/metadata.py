"""Metadados e proveniencia das instancias geradas na Fase 2."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Mapping

# Compatibilidade: VersaoGerador permanece como alias de tipo para o campo
# ``gerador``. O valor versionado e a constante publica VERSAO_GERADOR, definida
# em params.py e reexportada por este pacote.
VersaoGerador = str


@dataclass(frozen=True)
class Proveniencia:
    gerador: str
    family_id: str
    status_familia: str
    instance_id: str
    parametros: Mapping[str, Any]
    definicao_semantica: str
    convencao: str
    realization_id: str
    transformacao: str | None = None
    detalhes_transformacao: Mapping[str, Any] | None = None
    verificacoes: Mapping[str, bool] | None = None

    def como_documento(self) -> dict[str, Any]:
        return {
            "gerador": self.gerador,
            "family_id": self.family_id,
            "status_familia": self.status_familia,
            "instance_id": self.instance_id,
            "parametros": dict(self.parametros),
            "definicao_semantica": self.definicao_semantica,
            "convencao": self.convencao,
            "realization_id": self.realization_id,
            "transformacao": self.transformacao,
            "detalhes_transformacao": dict(self.detalhes_transformacao or {}),
            "verificacoes": dict(self.verificacoes or {}),
        }
