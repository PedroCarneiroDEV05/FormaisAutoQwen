"""Orquestrador determinístico de geração do dataset V4 Fase 3."""

from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path
from typing import Any

from ..params import VERSAO_GERADOR
from .auditoria import auditar_dataset
from .catalogos import (
    catalogo_conceituais,
    catalogo_instancias,
    catalogo_realizacoes,
    mapa_splits_fundamentos,
    mapa_splits_realizacoes,
)
from .esquema import validar_registros
from .tarefas import (
    tarefas_compostas,
    tarefas_conceituais,
    tarefas_eq,
    tarefas_erros,
    tarefas_fundamentos,
    tarefas_regulares,
)

NOME_DATASET = "dataset.jsonl"
NOME_MANIFESTO = "manifest.json"
NOME_HASHES = "hashes.txt"


def _json(value: Any) -> str:
    return json.dumps(value, ensure_ascii=False, sort_keys=True, indent=2) + "\n"


def _sha256(caminho: Path) -> str:
    return hashlib.sha256(caminho.read_bytes()).hexdigest()


def _serializar_instancia(item: Any) -> dict[str, Any]:
    return {
        "instance_id": item.instance_id,
        "family_id": item.family_id,
        "papel": item.papel,
        "alphabet": list(item.alphabet),
        "values": dict(item.values),
        "definicao_semantica": item.definicao_semantica,
    }


def _serializar_realizacao(item: Any) -> dict[str, Any]:
    return {
        "realization_id": item.realization_id,
        "instance_id": item.instance_id,
        "family_id": item.family_id,
        "natureza": item.natureza,
        "variant_id": item.variant_id,
        "transformation_id": item.transformation_id,
        "source_ids": list(item.source_ids),
        "split": item.split,
        "afd": item.afd.documento_original,
        "proveniencia": item.proveniencia.como_documento(),
    }


def _escrever(caminho: Path, conteudo: str) -> None:
    caminho.parent.mkdir(parents=True, exist_ok=True)
    with caminho.open("w", encoding="utf-8", newline="\n") as arquivo:
        arquivo.write(conteudo)


def gerar_dataset(saida: Path) -> dict[str, Any]:
    """Gera todos os artefatos em um diretorio novo e exclusivo."""
    destino = Path(saida).resolve()
    if destino.exists() and any(destino.iterdir()):
        raise RuntimeError(f"Diretorio de saida nao vazio: {destino}")
    destino.mkdir(parents=True, exist_ok=True)

    instancias = catalogo_instancias()
    realizacoes = catalogo_realizacoes()
    regulares = realizacoes["regular"]
    eq = realizacoes["eq"]
    auxiliares = realizacoes["aux_erro"]

    registros: list[dict[str, Any]] = []
    registros.extend(tarefas_regulares(regulares))
    registros.extend(tarefas_eq(eq))
    registros.extend(tarefas_conceituais(instancias["conceitual"]))
    registros.extend(tarefas_fundamentos())
    erros, k = tarefas_erros(regulares, auxiliares)
    registros.extend(erros)
    registros.extend(tarefas_compostas(regulares))
    registros.sort(key=lambda item: item["task_id"])

    problemas_contrato = validar_registros(registros)
    if problemas_contrato:
        raise RuntimeError("Contrato violado: " + "; ".join(problemas_contrato[:10]))

    catalogo_instancias_doc = {
        "regular": [_serializar_instancia(item) for item in instancias["regular"]],
        "eq_parent": [_serializar_instancia(item) for item in instancias["eq_parent"]],
        "conceitual": [_serializar_instancia(item) for item in instancias["conceitual"]],
    }
    catalogo_realizacoes_doc = {
        "regular": [_serializar_realizacao(item) for item in regulares],
        "eq": [_serializar_realizacao(item) for item in eq],
        "aux_erro": [_serializar_realizacao(item) for item in auxiliares],
    }
    catalogos_para_auditoria = {
        "instancias": [item for grupo in catalogo_instancias_doc.values() for item in grupo],
        "realizacoes": [item for grupo in catalogo_realizacoes_doc.values() for item in grupo],
    }
    auditoria = auditar_dataset(registros, k=k, catalogos=catalogos_para_auditoria)
    if not auditoria["coerente"]:
        raise RuntimeError("Auditoria reprovou: " + "; ".join(auditoria["erros"][:10]))

    conteudo_dataset = "".join(
        json.dumps(item, ensure_ascii=False, sort_keys=True, separators=(",", ":")) + "\n"
        for item in registros
    )
    _escrever(destino / NOME_DATASET, conteudo_dataset)

    from .adapter import converter_arquivo
    convertidos = converter_arquivo(destino / NOME_DATASET, destino / "messages.jsonl")
    _escrever(destino / "relatorio_conversao.json", _json({
        "convertidos": convertidos,
        "registros_originais": len(registros),
        "formato": "messages",
        "adapter": "src/geradores_v4/fase3/adapter.py",
        "schema": "configs/v4-fase3-messages.schema.json",
    }))

    _escrever(destino / "catalogo_instancias.json", _json(catalogo_instancias_doc))
    _escrever(destino / "catalogo_realizacoes.json", _json(catalogo_realizacoes_doc))
    _escrever(destino / "relatorio_quantitativos.json", _json({
        "contagens": auditoria["contagens"],
        "total_principal": auditoria["total_principal"],
        "total_geral": auditoria["total_geral"],
        "k": k,
        "formula_principal": f"{auditoria['total_principal']} = 988 - 4*{k}",
        "formula_geral": f"{auditoria['total_geral']} = 1036 - 4*{k}",
    }))
    _escrever(destino / "relatorio_validacao.json", _json(auditoria))

    arquivos_hash = [
        NOME_DATASET,
        "messages.jsonl",
        "relatorio_conversao.json",
        "catalogo_instancias.json",
        "catalogo_realizacoes.json",
        "relatorio_quantitativos.json",
        "relatorio_validacao.json",
    ]
    hashes = {nome: _sha256(destino / nome) for nome in arquivos_hash}
    _escrever(destino / NOME_HASHES, _json(hashes))

    manifesto = {
        "schema_version": "v4-fase3-manifest-2",
        "gerador": VERSAO_GERADOR + "+fase3-corrigida",
        "quantitativos": auditoria["contagens"],
        "total_principal": auditoria["total_principal"],
        "total_geral": auditoria["total_geral"],
        "k": k,
        "splits": {
            "fundamentos": mapa_splits_fundamentos(),
            "realizacoes": mapa_splits_realizacoes(),
        },
        "decisoes": [
            "V0 e a realizacao-base; V1-V4 sao atributos, nao multiplicadores.",
            "T1-T4 geram AFDs derivados com proveniencia propria, fora de 96/112.",
            "Cada familia liberada tem 12 instancias regulares e 1 pai EQ.",
            "Segundo membro EQ por T3 com fallback T1, sempre verificado por equivalencia.",
            "Reservadas F03/F10/F11/F12 permanecem conceituais, sem AFD.",
            "FND22 removido por decisao de escopo; FND23/FND24 mantiveram IDs.",
            "Portadores de erro usam mutacao isolada: erros secundarios sao eliminados antes da emissao.",
            "Auxiliares de erro sao rastreados por realization_id quando nao pertencem ao catalogo de instancias.",
            "Compostos sao comparacoes semanticas autossuficientes entre instancias liberadas, sem F12.",
            "CC1-CC6 aplicadas as 24 instancias reservadas, uma por instancia, com respostas especificas por categoria.",
            "Prompts de tarefas com AFD incluem o documento completo; tarefas de construcao recebem a definicao sintatica, nao o AFD-resposta.",
            "Adapter record->messages determinístico, com system/user/assistant e sidecar de proveniencia.",
        ],
        "artefatos": {
            "dataset": {"arquivo": NOME_DATASET, "sha256": hashes[NOME_DATASET]},
            "messages": {"arquivo": "messages.jsonl", "sha256": hashes["messages.jsonl"]},
            "relatorio_conversao": {"arquivo": "relatorio_conversao.json", "sha256": hashes["relatorio_conversao.json"]},
            "catalogo_instancias": {"arquivo": "catalogo_instancias.json", "sha256": hashes["catalogo_instancias.json"]},
            "catalogo_realizacoes": {"arquivo": "catalogo_realizacoes.json", "sha256": hashes["catalogo_realizacoes.json"]},
            "relatorio_quantitativos": {"arquivo": "relatorio_quantitativos.json", "sha256": hashes["relatorio_quantitativos.json"]},
            "relatorio_validacao": {"arquivo": "relatorio_validacao.json", "sha256": hashes["relatorio_validacao.json"]},
            "hashes": {"arquivo": NOME_HASHES, "sha256": _sha256(destino / NOME_HASHES)},
        },
        "auditoria": {"coerente": auditoria["coerente"], "erros": auditoria["erros"]},
    }
    _escrever(destino / NOME_MANIFESTO, _json(manifesto))

    return {
        "diretorio": str(destino),
        "total_tarefas": len(registros),
        "k": k,
        "total_principal": auditoria["total_principal"],
        "total_geral": auditoria["total_geral"],
        "hash_dataset": hashes[NOME_DATASET],
        "hash_messages": hashes["messages.jsonl"],
        "convertidos": convertidos,
        "coerente": auditoria["coerente"],
    }


def main() -> None:
    parser = argparse.ArgumentParser(description="Gera o dataset V4 Fase 3")
    parser.add_argument("--saida", required=True, help="Diretorio novo e exclusivo")
    argumentos = parser.parse_args()
    resultado = gerar_dataset(Path(argumentos.saida))
    print(json.dumps(resultado, ensure_ascii=False, sort_keys=True))


if __name__ == "__main__":
    main()
