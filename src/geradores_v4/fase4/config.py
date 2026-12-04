"""Carregamento e validação estática das configurações V4."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

RAIZ = Path(__file__).resolve().parents[3]


def carregar_config(caminho: str | Path) -> dict[str, Any]:
    alvo = Path(caminho)
    if not alvo.is_absolute():
        alvo = RAIZ / alvo
    return json.loads(alvo.read_text(encoding="utf-8"))


def validar_config(
    training: dict[str, Any], lora: dict[str, Any]
) -> list[str]:
    """Valida contratos de treino e LoRA sem carregar bibliotecas externas."""
    erros: list[str] = []
    if not str(training.get("schema_version", "")).startswith("v4-fase4-training"):
        erros.append("schema_version de treinamento invalida")
    if not str(lora.get("schema_version", "")).startswith("v4-fase4-lora"):
        erros.append("schema_version de LoRA invalida")
    if training.get("base_model_id") != "Qwen/Qwen3-0.6B":
        erros.append("base_model_id diverge do modelo planejado")
    if training.get("trust_remote_code") is not False:
        erros.append("trust_remote_code deve ser false")
    if set(training.get("allowed_splits", [])) != {"train", "validation"}:
        erros.append("allowed_splits deve conter exatamente train e validation")
    if set(training.get("forbidden_splits", [])) != {"test_structural", "test_conceptual"}:
        erros.append("forbidden_splits deve conter exatamente os dois splits de teste")
    if set(training.get("allowed_splits", [])) & set(training.get("forbidden_splits", [])):
        erros.append("allowed e forbidden splits se sobrepoem")

    tokenizer = training.get("tokenizer", {})
    if tokenizer.get("use_chat_template") is not True:
        erros.append("chat template obrigatorio")
    if tokenizer.get("enable_thinking") is not False:
        erros.append("enable_thinking deve ser false no plano atual")
    if tokenizer.get("train_on_roles") != ["assistant"]:
        erros.append("treinamento deve ocorrer somente em assistant")
    if not {"system", "user"}.issubset(set(tokenizer.get("mask_roles", []))):
        erros.append("system e user devem ser mascarados")
    if tokenizer.get("mask_value") != -100:
        erros.append("mask_value deve ser -100")
    max_length = tokenizer.get("max_length", 0)
    if not isinstance(max_length, int) or max_length < 128:
        erros.append("max_length invalido")

    params = training.get("training", {})
    if params.get("num_train_epochs", 0) <= 0:
        erros.append("num_train_epochs deve ser positivo")
    if params.get("learning_rate", 0) <= 0:
        erros.append("learning_rate deve ser positivo")
    if params.get("gradient_accumulation_steps", 0) < 1:
        erros.append("gradient_accumulation_steps invalido")
    if params.get("per_device_train_batch_size", 0) < 1:
        erros.append("batch size invalido")
    if params.get("fp16") is not True or params.get("bf16") is not False:
        erros.append("plano T4 exige fp16=true e bf16=false")
    if params.get("packing") is not False:
        erros.append("packing deve ser false para preservar masking por Assistant")
    if not isinstance(params.get("seed"), int):
        erros.append("seed deve ser inteiro")

    if not isinstance(lora.get("r", 0), int) or lora["r"] <= 0:
        erros.append("r de LoRA invalido")
    if not isinstance(lora.get("lora_alpha", 0), int) or lora["lora_alpha"] <= 0:
        erros.append("lora_alpha invalido")
    dropout = lora.get("lora_dropout", -1)
    if not isinstance(dropout, (int, float)) or not 0 <= dropout <= 1:
        erros.append("lora_dropout fora do intervalo")
    if not lora.get("target_modules"):
        erros.append("target_modules nao pode ser vazio")
    return erros
