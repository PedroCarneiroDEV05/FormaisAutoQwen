"""Preparação determinística de train/validation sem carregar conjuntos de teste."""

from __future__ import annotations

import hashlib
import json
from pathlib import Path
from typing import Any, Iterable

SPLITES_PERMITIDOS: tuple[str, ...] = ("train", "validation")
PAPEIS_ESPERADOS: tuple[str, ...] = ("system", "user", "assistant")


def carregar_registros(
    caminho: str | Path,
    permitidos: Iterable[str] | None = SPLITES_PERMITIDOS,
    strict: bool = True,
) -> list[dict[str, Any]]:
    """Carrega registros, por padrão somente train/validation.

    A presença de qualquer split de teste no arquivo causa erro quando
    `permitidos` é o padrão: o pipeline de treinamento nunca deve carregar
    test_structural nem test_conceptual. Use `permitidos=None` apenas em
    auditorias que precisam inspecionar o arquivo completo sem treinar.
    """
    permitidos_set = set(permitidos) if permitidos is not None else None
    registro: list[dict[str, Any]] = []
    for numero, linha in enumerate(Path(caminho).read_text(encoding="utf-8").splitlines(), start=1):
        if not linha.strip():
            continue
        item = json.loads(linha)
        if permitidos_set is not None and item.get("split") not in permitidos_set:
            if strict:
                raise RuntimeError(
                    f"linha {numero}: split {item.get('split')!r} nao permitido no pipeline de treinamento"
                )
            continue
        registro.append(item)
    registro.sort(key=lambda item: item["task_id"])
    return registro


def construir_exemplo(registro: dict[str, Any]) -> dict[str, Any]:
    """Converte um registro messages em exemplo com plano de mascaramento."""
    mensagens = registro["messages"]
    if tuple(item["role"] for item in mensagens) != PAPEIS_ESPERADOS:
        raise RuntimeError(f"papeis inesperados em {registro['task_id']}")
    assistente = next(item["content"] for item in mensagens if item["role"] == "assistant")
    if not assistente.strip():
        raise RuntimeError(f"assistant vazio em {registro['task_id']}")
    prompt_text = "\n".join(
        item["content"] for item in mensagens if item["role"] in {"system", "user"}
    )
    if assistente in prompt_text:
        raise RuntimeError(f"resposta revelada no user em {registro['task_id']}")
    return {
        "task_id": registro["task_id"],
        "source_task_id": registro["source_task_id"],
        "split": registro["split"],
        "task_category": registro["task_category"],
        "messages": mensagens,
        "target_text": assistente,
        "prompt_text": prompt_text,
        "labels_plan": {
            "train_on_roles": ["assistant"],
            "mask_roles": ["system", "user"],
            "mask_value": -100,
            "append_eos_after_assistant": True,
            "mask_padding": True,
        },
        "metadata": {
            "rubric": registro["metadata"]["rubric"],
            "family_id": registro["metadata"]["family_id"],
            "source_ids": registro["metadata"]["source_ids"],
            "provenance": registro["metadata"]["provenance"],
        },
    }


def escrever_split(exemplos: list[dict[str, Any]], caminho: str | Path) -> Path:
    destino = Path(caminho)
    destino.parent.mkdir(parents=True, exist_ok=True)
    exemplos_ordenados = sorted(exemplos, key=lambda item: item["task_id"])
    with destino.open("w", encoding="utf-8", newline="\n") as arquivo:
        for exemplo in exemplos_ordenados:
            arquivo.write(
                json.dumps(exemplo, ensure_ascii=False, sort_keys=True, separators=(",", ":")) + "\n"
            )
    return destino


def estatisticas(exemplos: list[dict[str, Any]]) -> dict[str, Any]:
    por_split: dict[str, int] = {}
    por_categoria: dict[str, int] = {}
    caracteres_prompt: list[int] = []
    caracteres_resposta: list[int] = []
    for item in exemplos:
        por_split[item["split"]] = por_split.get(item["split"], 0) + 1
        por_categoria[item["task_category"]] = por_categoria.get(item["task_category"], 0) + 1
        caracteres_prompt.append(len(item["prompt_text"]))
        caracteres_resposta.append(len(item["target_text"]))
    return {
        "total": len(exemplos),
        "por_split": dict(sorted(por_split.items())),
        "por_categoria": dict(sorted(por_categoria.items())),
        "caracteres_prompt": {
            "min": min(caracteres_prompt) if caracteres_prompt else 0,
            "max": max(caracteres_prompt) if caracteres_prompt else 0,
            "media": round(sum(caracteres_prompt) / len(caracteres_prompt), 1) if caracteres_prompt else 0,
        },
        "caracteres_resposta": {
            "min": min(caracteres_resposta) if caracteres_resposta else 0,
            "max": max(caracteres_resposta) if caracteres_resposta else 0,
            "media": round(sum(caracteres_resposta) / len(caracteres_resposta), 1) if caracteres_resposta else 0,
        },
    }


def sha256(caminho: str | Path) -> str:
    return hashlib.sha256(Path(caminho).read_bytes()).hexdigest()
