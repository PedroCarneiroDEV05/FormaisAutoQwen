"""Adapter determinístico record -> messages para a Fase 3 V4.

O adapter nao altera o dataset de origem. Cada exemplo convertido mantém
`source_task_id`, split, categoria e proveniência em sidecar, permitindo
reconstruir exatamente o registro original sem misturar splits.
"""

from __future__ import annotations

import argparse
import json
from pathlib import Path
from typing import Any

from .esquema import validar_registro, _validar

RAIZ = Path(__file__).resolve().parents[3]
CAMINHO_SCHEMA = RAIZ / "configs" / "v4-fase3-messages.schema.json"

SYSTEM_PROMPT = (
    "Voce e um tutor de linguagens formais e automatos finitos. Responda de forma "
    "precisa, curta e verificavel. Use apenas a informacao fornecida na pergunta. "
    "Quando solicitado a diagnosticar, justifique com evidencia concreta. "
    "Nao invente estados, transicoes ou exemplos fora do contexto fornecido."
)


def carregar_schema() -> dict[str, Any]:
    return json.loads(CAMINHO_SCHEMA.read_text(encoding="utf-8"))


def converter_registro(registro: dict[str, Any]) -> dict[str, Any]:
    """Converte um registro do dataset em exemplo ChatML/message-based."""
    return {
        "task_id": f"MSG::{registro['task_id']}",
        "source_task_id": registro["task_id"],
        "split": registro["split"],
        "task_category": registro["task_category"],
        "messages": [
            {"role": "system", "content": SYSTEM_PROMPT},
            {"role": "user", "content": registro["prompt"]},
            {"role": "assistant", "content": registro["reference_answer"]},
        ],
        "metadata": {
            "rubric": registro["rubric"],
            "family_id": registro["family_id"],
            "source_ids": list(registro["source_ids"]),
            "provenance": registro["provenance"],
            "task_code": registro["task_code"],
            "variant_id": registro["variant_id"],
            "transformation_id": registro["transformation_id"],
        },
    }


def validar_exemplo(exemplo: dict[str, Any]) -> list[str]:
    return _validar(exemplo, carregar_schema(), "$")


def converter_arquivo(entrada: Path, saida: Path) -> int:
    registros = [json.loads(linha) for linha in Path(entrada).read_text(encoding="utf-8").splitlines()]
    exemplos = [converter_registro(registro) for registro in registros]
    exemplos.sort(key=lambda item: item["task_id"])
    erros: list[str] = []
    for exemplo in exemplos:
        erros.extend(f"{exemplo['task_id']}: {item}" for item in validar_exemplo(exemplo))
    if erros:
        raise RuntimeError("Adapter produziu exemplos invalidos: " + "; ".join(erros[:10]))
    destino = Path(saida)
    destino.parent.mkdir(parents=True, exist_ok=True)
    with destino.open("w", encoding="utf-8", newline="\n") as arquivo:
        for exemplo in exemplos:
            arquivo.write(json.dumps(exemplo, ensure_ascii=False, sort_keys=True, separators=(",", ":")) + "\n")
    return len(exemplos)


def main() -> None:
    parser = argparse.ArgumentParser(description="Converte dataset V4 Fase 3 para mensagens de treinamento")
    parser.add_argument("--entrada", required=True)
    parser.add_argument("--saida", required=True)
    argumentos = parser.parse_args()
    total = converter_arquivo(Path(argumentos.entrada), Path(argumentos.saida))
    print(json.dumps({"convertidos": total, "saida": argumentos.saida}, ensure_ascii=False, sort_keys=True))


if __name__ == "__main__":
    main()
