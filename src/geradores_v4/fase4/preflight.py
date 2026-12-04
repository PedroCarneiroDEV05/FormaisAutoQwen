"""Verificações pré-treinamento sem modelo, tokenizer ou treinamento."""

from __future__ import annotations

import json
from collections import Counter
from pathlib import Path
from typing import Any

from .config import carregar_config, validar_config
from .data_pipeline import carregar_registros, construir_exemplo, estatisticas, sha256

RAIZ = Path(__file__).resolve().parents[3]
HASH_MESSAGES_OFICIAL = "24a6e70c1785c27705071fc8c6c35121721b73a4be66f5091e9e57c7089de7db"


def executar_preflight(
    caminho_messages: str | Path,
    caminho_training: str | Path = "configs/training_v4_config.json",
    caminho_lora: str | Path = "configs/lora_v4_config.json",
) -> dict[str, Any]:
    training = carregar_config(caminho_training)
    lora = carregar_config(caminho_lora)
    erros = validar_config(training, lora)
    checagens: dict[str, bool] = {}
    caminho = Path(caminho_messages)
    checagens["dataset_existe"] = caminho.is_file()
    if not checagens["dataset_existe"]:
        return {"aprovado": False, "erros": erros + ["dataset ausente"], "checagens": checagens}

    digest = sha256(caminho)
    checagens["hash_dataset_oficial"] = digest == HASH_MESSAGES_OFICIAL
    if not checagens["hash_dataset_oficial"]:
        erros.append("hash do dataset diverge do artefato aprovado")

    manifesto = json.loads(
        (RAIZ / "data" / "v4_fase3_corrigida" / "manifest.json").read_text(encoding="utf-8")
    )
    checagens["manifesto_coerente"] = bool(manifesto.get("auditoria", {}).get("coerente"))
    checagens["manifesto_hash_messages"] = (
        manifesto.get("artefatos", {}).get("messages", {}).get("sha256") == digest
    )
    if not checagens["manifesto_coerente"]:
        erros.append("manifesto do dataset nao esta coerente")
    if not checagens["manifesto_hash_messages"]:
        erros.append("manifesto nao registra o hash real de messages.jsonl")

    # Inspeção completa apenas para auditoria; nunca usada para treinamento.
    todos = carregar_registros(caminho, permitidos=None)
    contagens_fonte = Counter(item["split"] for item in todos)
    checagens["fonte_tem_splits_de_teste"] = (
        contagens_fonte.get("test_structural", 0) > 0
        and contagens_fonte.get("test_conceptual", 0) > 0
    )
    registros = carregar_registros(caminho, permitidos=training["allowed_splits"], strict=False)
    try:
        carregar_registros(caminho)  # modo estrito deve rejeitar qualquer split de teste
        checagens["loader_rejeita_teste"] = False
        erros.append("loader estrito nao rejeitou splits de teste")
    except RuntimeError:
        checagens["loader_rejeita_teste"] = True
    checagens["sem_splits_de_teste"] = bool(registros) and all(
        item["split"] in {"train", "validation"} for item in registros
    )
    if not registros:
        return {"aprovado": False, "erros": erros, "checagens": checagens}

    exemplos = []
    for indice, registro in enumerate(registros):
        try:
            exemplos.append(construir_exemplo(registro))
        except Exception as exc:
            erros.append(f"registro {indice}: {exc}")
            break
    checagens["mensagens_validas"] = len(exemplos) == len(registros)
    checagens ["assistant_nao_vazio"] = all(bool(item["target_text"].strip()) for item in exemplos)
    checagens ["resposta_fora_do_user"] = all(
        item["target_text"] not in item["prompt_text"] for item in exemplos
    )
    checagens ["papeis_corretos"] = all(
        [m["role"] for m in item["messages"]] == ["system", "user", "assistant"]
        for item in exemplos
    )
    checagens ["source_ids_unicos"] = len({item["source_task_id"] for item in exemplos}) == len(exemplos)
    checagens ["ordem_deterministica"] = [item["task_id"] for item in exemplos] == sorted(
        item["task_id"] for item in exemplos
    )

    contagens = Counter(item["split"] for item in exemplos)
    esperado = training.get("expected_split_counts", {"train": 384, "validation": 184})
    checagens ["contagens_split"] = all(contagens.get(chave) == valor for chave, valor in esperado.items())
    if not checagens["contagens_split"]:
        erros.append(f"contagens de split divergentes: {dict(contagens)}")

    stats = estatisticas(exemplos)
    checagens ["limite_caracteres_razoavel"] = stats["caracteres_prompt"]["max"] < 8000
    if not checagens["limite_caracteres_razoavel"]:
        erros.append("prompt muito longo para o limite de tokens planejado")

    return {
        "aprovado": not erros,
        "erros": erros,
        "checagens": dict(sorted(checagens.items())),
        "contagens": dict(sorted(contagens.items())),
        "contagens_fonte": dict(sorted(contagens_fonte.items())),
        "estatisticas": stats,
        "hash_messages": digest,
        "limitacoes": [
            "Nao ha tokenizer carregado: comprimento real em tokens nao foi medido.",
            "Nao ha bibliotecas transformers/peft/trl instaladas: compatibilidade com Qwen3-0.6B nao foi testada.",
            "Nao foi executado treinamento, inferencia ou avaliacao de modelo.",
        ],
        "config": {
            "modelo": training.get("base_model_id"),
            "max_length": training.get("tokenizer", {}).get("max_length"),
            "enable_thinking": training.get("tokenizer", {}).get("enable_thinking"),
            "train_on_roles": training.get("tokenizer", {}).get("train_on_roles"),
            "lora_r": lora.get("r"),
            "lora_alpha": lora.get("lora_alpha"),
        },
    }
