"""Prepara train/validation V4 para futuro fine-tuning, sem treinar."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
if str(RAIZ) not in sys.path:
    sys.path.insert(0, str(RAIZ))

from src.geradores_v4.fase4.config import carregar_config
from src.geradores_v4.fase4.data_pipeline import (
    carregar_registros,
    construir_exemplo,
    escrever_split,
    estatisticas,
    sha256,
)
from src.geradores_v4.fase4.preflight import executar_preflight


def main() -> None:
    parser = argparse.ArgumentParser(description="Prepara splits de treino V4 (sem treinamento)")
    parser.add_argument("--entrada", default="data/v4_fase3_corrigida/messages.jsonl")
    parser.add_argument("--config", default="configs/training_v4_config.json")
    parser.add_argument("--lora", default="configs/lora_v4_config.json")
    parser.add_argument("--saida", default="data/v4_fase4_preparado")
    argumentos = parser.parse_args()

    destino = Path(argumentos.saida).resolve()
    if destino.exists() and any(destino.iterdir()):
        raise RuntimeError(f"Diretorio de saida nao vazio: {destino}")
    destino.mkdir(parents=True, exist_ok=True)

    relatorio = executar_preflight(argumentos.entrada, argumentos.config, argumentos.lora)
    if not relatorio["aprovado"]:
        raise RuntimeError("Preflight reprovou: " + "; ".join(relatorio["erros"][:10]))

    training_config = carregar_config(argumentos.config)
    registros = carregar_registros(
        argumentos.entrada, permitidos=training_config["allowed_splits"], strict=False
    )
    exemplos = [construir_exemplo(item) for item in registros]
    por_split = {
        split: [item for item in exemplos if item["split"] == split]
        for split in ("train", "validation")
    }
    arquivos = {
        split: escrever_split(itens, destino / f"{split}.jsonl")
        for split, itens in por_split.items()
    }
    (destino / "relatorio_preflight.json").write_text(
        json.dumps(relatorio, ensure_ascii=False, sort_keys=True, indent=2) + "\n",
        encoding="utf-8",
    )
    contagens = {
        split: {"exemplos": len(itens), "estatisticas": estatisticas(itens)}
        for split, itens in por_split.items()
    }
    (destino / "relatorio_contagens.json").write_text(
        json.dumps(contagens, ensure_ascii=False, sort_keys=True, indent=2) + "\n",
        encoding="utf-8",
    )
    hashes = {
        "source_messages": sha256(argumentos.entrada),
        **{f"{split}.jsonl": sha256(caminho) for split, caminho in arquivos.items()},
        "relatorio_preflight.json": sha256(destino / "relatorio_preflight.json"),
        "relatorio_contagens.json": sha256(destino / "relatorio_contagens.json"),
    }
    (destino / "hashes.txt").write_text(
        json.dumps(hashes, ensure_ascii=False, sort_keys=True, indent=2) + "\n",
        encoding="utf-8",
    )
    print(
        json.dumps(
            {
                "aprovado": relatorio["aprovado"],
                "train": len(por_split["train"]),
                "validation": len(por_split["validation"]),
                "diretorio": str(destino),
                "hashes": hashes,
            },
            ensure_ascii=False,
            sort_keys=True,
        )
    )


if __name__ == "__main__":
    main()
