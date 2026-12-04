"""Auditoria automatica da Fase 3: quantitativos, splits e integridade."""

from __future__ import annotations

from collections import Counter, defaultdict
from typing import Any

from src.verificadores_v4 import AFDCanonico, validar_documento, validar_estrutura

from ..families import familias_reservadas
from .catalogos import mapa_splits_fundamentos
from .esquema import validar_registros

SPLITS = ("train", "validation", "test_structural", "test_conceptual")


def verificar_autossuficiencia(registros: list[dict[str, Any]]) -> list[str]:
    """Verifica se a entrada do modelo contem o contexto necessario."""
    erros: list[str] = []
    for item in registros:
        prompt = item["prompt"]
        category = item["task_category"]
        code = item["task_code"]
        if category == "regular_com_afd":
            if "AFD:" not in prompt and "Documento AFD:" not in prompt and "Definicao da linguagem:" not in prompt:
                erros.append(f"{item['task_id']}: sem contexto AFD/definicao no prompt")
            if code in {"S1", "S2", "S3"} and "Palavra:" not in prompt:
                erros.append(f"{item['task_id']}: simulacao sem palavra no prompt")
            if item["reference_answer"][:30] in prompt:
                erros.append(f"{item['task_id']}: resposta revelada no prompt")
        elif category == "EQ":
            if prompt.count('"schema_version"') < 2:
                erros.append(f"{item['task_id']}: prompt nao contem os dois AFDs")
            if "EQUIVALENTES" in prompt:
                erros.append(f"{item['task_id']}: veredito revelado no prompt")
        elif category == "composta":
            if "Instancia A" not in prompt or "Instancia B" not in prompt:
                erros.append(f"{item['task_id']}: prompt composto sem definicoes de origem")
        elif category == "portador_erro":
            if '"delta"' not in prompt and '"erro' not in prompt:
                erros.append(f"{item['task_id']}: documento mutado ausente do prompt")
        elif category == "conceitual_sem_afd":
            if '"delta"' in prompt or "Q0" in prompt:
                erros.append(f"{item['task_id']}: tarefa conceitual com estrutura de AFD")
    return erros


def _contar(registros: list[dict[str, Any]]) -> dict[str, Any]:
    por_categoria = Counter(item["task_category"] for item in registros)
    por_split = Counter(item["split"] for item in registros)
    por_categoria_split = Counter((item["task_category"], item["split"]) for item in registros)
    return {
        "total": len(registros),
        "por_categoria": dict(sorted(por_categoria.items())),
        "por_split": dict(sorted(por_split.items())),
        "por_categoria_split": {
            f"{categoria}@{split}": quantidade
            for (categoria, split), quantidade in sorted(por_categoria_split.items())
        },
    }


def auditar_dataset(
    registros: list[dict[str, Any]],
    *,
    k: int,
    catalogos: dict[str, list[Any]] | None = None,
) -> dict[str, Any]:
    erros: list[str] = []
    erros.extend(validar_registros(registros))
    autossuficiencia = verificar_autossuficiencia(registros)
    erros.extend(autossuficiencia)

    ids = [item["task_id"] for item in registros]
    if len(ids) != len(set(ids)):
        erros.append("task_id duplicado")
    prompts = [item["prompt"] for item in registros]
    if len(prompts) != len(set(prompts)):
        duplicatas = [texto for texto, conta in Counter(prompts).items() if conta > 1]
        erros.append(f"prompts exatos duplicados: {len(duplicatas)}")

    por_categoria = Counter(item["task_category"] for item in registros)
    por_split = Counter(item["split"] for item in registros)
    esperado_categoria = {
        "regular_com_afd": 576,
        "EQ": 8,
        "conceitual_sem_afd": 144,
        "fundamento": 92,
        "composta": 48,
        "portador_erro": 168 - 4 * k,
    }
    for categoria, quantidade in esperado_categoria.items():
        if por_categoria.get(categoria, 0) != quantidade:
            erros.append(
                f"{categoria}: obtido {por_categoria.get(categoria, 0)}, esperado {quantidade}"
            )
    if any(categoria not in esperado_categoria for categoria in por_categoria):
        erros.append("categoria de tarefa desconhecida")

    principal = sum(quantidade for categoria, quantidade in por_categoria.items() if categoria != "composta")
    geral = principal + por_categoria.get("composta", 0)
    if principal != 988 - 4 * k:
        erros.append(f"total principal {principal} != {988 - 4 * k}")
    if geral != 1036 - 4 * k:
        erros.append(f"total geral {geral} != {1036 - 4 * k}")

    esperado_split_categoria = {
        ("regular_com_afd", "train"): 240,
        ("regular_com_afd", "validation"): 144,
        ("regular_com_afd", "test_structural"): 192,
        ("EQ", "test_structural"): 8,
        ("conceitual_sem_afd", "test_conceptual"): 144,
        ("fundamento", "train"): 48,
        ("fundamento", "validation"): 16,
        ("fundamento", "test_structural"): 16,
        ("fundamento", "test_conceptual"): 12,
        ("composta", "test_structural"): 48,
        ("portador_erro", "train"): 96 - 4 * k,
        ("portador_erro", "validation"): 24,
        ("portador_erro", "test_structural"): 24,
        ("portador_erro", "test_conceptual"): 24,
    }
    obtido = Counter((item["task_category"], item["split"]) for item in registros)
    for chave, quantidade in esperado_split_categoria.items():
        if obtido.get(chave, 0) != quantidade:
            erros.append(f"{chave[0]}@{chave[1]}: obtido {obtido.get(chave, 0)}, esperado {quantidade}")
    for chave in obtido:
        if chave not in esperado_split_categoria:
            erros.append(f"combinacao categoria/split nao aprovada: {chave}")

    if por_split.get("test_conceptual", 0) < 12:
        erros.append("test_conceptual sem os fundamentos esperados")

    reservadas = {familia.codigo for familia in familias_reservadas()}
    for item in registros:
        if item["family_id"] in reservadas:
            if item["task_category"] != "conceitual_sem_afd":
                erros.append(f"familia reservada fora de tarefa conceitual: {item['task_id']}")
            if item["realization_id"] is not None or not item["metadata"].get("sem_afd"):
                erros.append(f"familia reservada com AFD: {item['task_id']}")
        if item["task_id"].startswith("F3-FND-FND22") or item.get("instance_id") == "FND22":
            erros.append(f"FND22 reintroduzido: {item['task_id']}")

    fontes_conhecidas: set[str] = set()
    if catalogos:
        for instancia in catalogos.get("instancias", []):
            fontes_conhecidas.add(instancia["instance_id"])
        for realizacao in catalogos.get("realizacoes", []):
            fontes_conhecidas.add(realizacao["realization_id"])
            fontes_conhecidas.add(realizacao["instance_id"])

    for item in registros:
        if not item["source_ids"]:
            erros.append(f"source_ids vazio: {item['task_id']}")
        if not item["provenance"]:
            erros.append(f"proveniencia vazia: {item['task_id']}")
        if fontes_conhecidas:
            for source in item["source_ids"]:
                if source not in fontes_conhecidas and not source.startswith("FND"):
                    erros.append(f"fonte nao catalogada: {item['task_id']} -> {source}")

    for item in registros:
        afd_documento = item["metadata"].get("afd")
        if afd_documento is not None:
            if validar_documento(afd_documento):
                erros.append(f"schema do AFD invalido: {item['task_id']}")
            if not validar_estrutura(afd_documento).valido:
                erros.append(f"estrutura do AFD invalida: {item['task_id']}")
        for documento in item["metadata"].get("afds", []):
            if validar_documento(documento):
                erros.append(f"schema de AFD EQ invalido: {item['task_id']}")
            if not validar_estrutura(documento).valido:
                erros.append(f"estrutura de AFD EQ invalida: {item['task_id']}")

    grupos: dict[str, set[str]] = defaultdict(set)
    for item in registros:
        if item["task_category"] == "regular_com_afd":
            grupos[f"realizacao:{item['realization_id']}"].add(item["split"])
        if item["task_category"] == "fundamento":
            grupos[f"fundamento:{item['instance_id']}"].add(item["split"])
        if item["task_category"] == "EQ":
            grupos[f"eq:{item['parent_instance_id']}"].add(item["split"])
        if item["task_category"] == "conceitual_sem_afd":
            grupos[f"cc:{item['source_ids'][0]}"].add(item["split"])
    for chave, splits in grupos.items():
        if len(splits) != 1:
            erros.append(f"vazamento de split em {chave}: {sorted(splits)}")

    splits_fundamentos = mapa_splits_fundamentos()
    for item in registros:
        if item["task_category"] == "fundamento":
            atomo = item["instance_id"]
            if splits_fundamentos.get(atomo) != item["split"]:
                erros.append(f"split de fundamento divergente: {atomo}")

    return {
        "coerente": not erros,
        "erros": erros,
        "autossuficiencia": {"coerente": not autossuficiencia, "erros": autossuficiencia},
        "k": k,
        "contagens": _contar(registros),
        "total_principal": principal,
        "total_geral": geral,
    }
