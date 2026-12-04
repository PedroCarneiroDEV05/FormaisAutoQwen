"""Script CLI para gerar, validar, dividir e documentar o dataset FormaisAutoQwen V3 Corrigido."""

from __future__ import annotations

import argparse
import json
import sys
from collections import Counter
from pathlib import Path

RAIZ_IMPLEMENTACAO = Path(__file__).resolve().parent.parent
if str(RAIZ_IMPLEMENTACAO) not in sys.path:
    sys.path.insert(0, str(RAIZ_IMPLEMENTACAO))

from src.dataset_generator_v2 import gerar_dataset_v3_corrigido  # noqa: E402
from src.dataset_validator_v2 import (  # noqa: E402
    _TOKENIZER_PATH,
    carregar_tokenizer,
    deduplicar,
    dividir_sem_vazamento_v2,
    gerar_relatorio_v3_corrigida,
    validar_schema,
    verificar_sem_nome_vazamento,
    verificar_sem_vazamento_estrutural,
)


def _exportar_jsonl(exemplos: list[dict], caminho: Path) -> None:
    caminho.parent.mkdir(parents=True, exist_ok=True)
    with caminho.open("w", encoding="utf-8") as f:
        for ex in exemplos:
            f.write(json.dumps(ex, ensure_ascii=False) + "\n")


def executar_pipeline(pasta_saida: Path, seed: int = 42) -> int:
    """Executa geração, validação, divisão sem vazamento e geração de relatórios."""
    brutos = gerar_dataset_v3_corrigido(semente=seed)
    brutos_dicts = [ex.to_jsonl_dict() for ex in brutos]

    unicos, duplicatas_removidas = deduplicar(brutos_dicts)
    problemas_schema = validar_schema(unicos)
    vazamentos_nome = verificar_sem_nome_vazamento(unicos)

    train, val, test = dividir_sem_vazamento_v2(
        unicos,
        proporcoes=(0.80, 0.10, 0.10),
        semente=seed,
        garantir_categorias=True,
    )
    sobreposicoes = verificar_sem_vazamento_estrutural(train, val, test)

    tokenizer_carregado = carregar_tokenizer()
    # Importar _TOKENIZER_PATH atualizado após carregar_tokenizer()
    import src.dataset_validator_v2 as dv2
    tok_path = dv2._TOKENIZER_PATH

    pasta_saida.mkdir(parents=True, exist_ok=True)
    _exportar_jsonl(train, pasta_saida / "train.jsonl")
    _exportar_jsonl(val, pasta_saida / "val.jsonl")
    _exportar_jsonl(test, pasta_saida / "test.jsonl")

    relatorio_md = gerar_relatorio_v3_corrigida(
        train=train,
        val=val,
        test=test,
        problemas_schema=problemas_schema,
        vazamentos_nome=vazamentos_nome,
        sobreposicoes=sobreposicoes,
        tokenizer_carregado=tokenizer_carregado,
        tokenizer_path=tok_path,
    )
    (pasta_saida / "relatorio_dataset_v3_corrigida.md").write_text(
        relatorio_md, encoding="utf-8"
    )

    amostras: dict[str, dict] = {}
    for ex in unicos:
        cat = ex["categoria"]
        if cat not in amostras:
            amostras[cat] = {
                "categoria": cat,
                "familia_canonica": ex["familia_canonica"],
                "metadados": ex.get("metadados", {}),
                "messages": ex["messages"],
            }
    (pasta_saida / "amostras_por_categoria.json").write_text(
        json.dumps(amostras, ensure_ascii=False, indent=2),
        encoding="utf-8",
    )

    dist_cat = Counter(ex["categoria"] for ex in unicos)
    print("Dataset V3 Corrigido gerado e validado:")
    print(f"- Bruto: {len(brutos_dicts)} | Único: {len(unicos)} | Duplicatas removidas: {duplicatas_removidas}")
    print(f"- Splits: train={len(train)}, val={len(val)}, test={len(test)}")
    print(f"- Categorias: {dict(sorted(dist_cat.items()))}")
    print(f"- Problemas de schema: {len(problemas_schema)}")
    print(f"- Vazamentos de nome: {len(vazamentos_nome)}")
    print(f"- Sobreposições estruturais: { {k: len(v) for k, v in sobreposicoes.items()} }")
    print(f"- Tokenizer local carregado: {tokenizer_carregado} ({tok_path})")
    print(f"- Saída: {pasta_saida}")

    tem_erro_critico = (
        any(p.gravidade == "CRITICO" for p in problemas_schema)
        or len(vazamentos_nome) > 0
        or any(len(v) > 0 for v in sobreposicoes.values())
    )
    return 1 if tem_erro_critico else 0


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Gera e valida o dataset FormaisAutoQwen V3 Corrigido."
    )
    parser.add_argument(
        "--output-dir",
        type=Path,
        default=RAIZ_IMPLEMENTACAO / "data" / "v3_corrigida",
        help="Diretório de saída para train/val/test JSONL e relatórios.",
    )
    parser.add_argument("--seed", type=int, default=42, help="Semente determinística.")
    args = parser.parse_args()
    return executar_pipeline(pasta_saida=args.output_dir, seed=args.seed)


if __name__ == "__main__":
    raise SystemExit(main())
