"""Script CLI para gerar, validar, dividir e documentar o dataset FormaisAutoQwen V3."""

from __future__ import annotations

import argparse
import json
import sys
from dataclasses import asdict
from pathlib import Path

RAIZ_IMPLEMENTACAO = Path(__file__).resolve().parent.parent
if str(RAIZ_IMPLEMENTACAO) not in sys.path:
    sys.path.insert(0, str(RAIZ_IMPLEMENTACAO))

from src.dataset_generator import gerar_dataset_v3_completo  # noqa: E402
from src.dataset_validator import (  # noqa: E402
    auditar_dataset_legado_v3,
    construir_auditoria,
    deduplicar_exemplos,
    dividir_sem_vazamento,
    exportar_splits_jsonl,
    gerar_relatorio_markdown,
    validar_exemplos_gerados,
    verificar_sobreposicao_treino_com_legado,
    verificar_vazamento_splits,
)


def _descobrir_caminhos_legado(raiz_repo: Path) -> tuple[Path | None, list[Path]]:
    """Localiza (somente leitura) o backup legado se presente na pasta pai."""
    pasta_pai = raiz_repo.parent
    candidatos_v3 = list(pasta_pai.glob("FormaisAutoQwen_backup_*/**/data/afd_v3.jsonl"))
    candidatos_eval_v3 = list(pasta_pai.glob("FormaisAutoQwen_backup_*/**/data/avaliacao_afd_v3.jsonl"))
    candidatos_eval_ind = list(
        pasta_pai.glob("FormaisAutoQwen_backup_*/**/resultados/avaliacao_independente_base_vs_v2_20261030.json")
    )
    afd_v3 = candidatos_v3[0] if candidatos_v3 else None
    evals = [p for p in (candidatos_eval_v3[:1] + candidatos_eval_ind[:1]) if p.is_file()]
    return afd_v3, evals


def executar_pipeline(pasta_saida: Path, seed: int = 42) -> int:
    """Executa toda a etapa de geração, validação e exportação do dataset V3."""
    brutos = gerar_dataset_v3_completo(seed=seed)
    unicos, duplicatas_removidas = deduplicar_exemplos(brutos)
    erros_validacao = validar_exemplos_gerados(unicos)

    splits = dividir_sem_vazamento(unicos, seed=seed)
    vazamentos = verificar_vazamento_splits(splits)

    legado_v3_path, evals_legado = _descobrir_caminhos_legado(RAIZ_IMPLEMENTACAO)
    auditoria_legado = auditar_dataset_legado_v3(legado_v3_path, evals_legado)
    sobreposicoes = verificar_sobreposicao_treino_com_legado(splits["train"], evals_legado)

    auditoria = construir_auditoria(
        total_bruto=len(brutos),
        exemplos_unicos=unicos,
        duplicatas_removidas=duplicatas_removidas,
        splits=splits,
        erros_validacao=erros_validacao,
        vazamentos=vazamentos,
        sobreposicoes_legado=sobreposicoes,
        auditoria_legado=auditoria_legado,
    )

    arquivos = exportar_splits_jsonl(splits, pasta_saida)

    relatorio_md = gerar_relatorio_markdown(auditoria)
    (pasta_saida / "relatorio_dataset_v3.md").write_text(relatorio_md, encoding="utf-8")
    (pasta_saida / "relatorio_dataset_v3.json").write_text(
        json.dumps(asdict(auditoria), ensure_ascii=False, indent=2),
        encoding="utf-8",
    )

    amostras: dict[str, dict[str, object]] = {}
    for ex in unicos:
        if ex.categoria not in amostras:
            amostras[ex.categoria] = {
                "exemplo_id": ex.exemplo_id,
                "num_estados": ex.num_estados,
                "alfabeto": ex.alfabeto,
                "messages": ex.para_jsonl_dict()["messages"],
            }
    (pasta_saida / "amostras_por_categoria.json").write_text(
        json.dumps(amostras, ensure_ascii=False, indent=2),
        encoding="utf-8",
    )

    print("Dataset V3 gerado e validado com sucesso:")
    print(f"- Total bruto: {auditoria.total_bruto} | Único: {auditoria.total_valido_unico} | Duplicatas: {auditoria.duplicatas_removidas}")
    print(f"- Splits: {auditoria.distribuicao_splits}")
    print(f"- Categorias: {auditoria.distribuicao_categorias}")
    print(f"- Erros de validação: {len(auditoria.erros_validacao)} | Vazamentos: {len(auditoria.vazamentos_entre_splits)}")
    for nome, arq in arquivos.items():
        print(f"  -> {nome}: {arq}")
    print(f"  -> relatorio: {pasta_saida / 'relatorio_dataset_v3.md'}")

    if erros_validacao or vazamentos or sobreposicoes:
        return 1
    return 0


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Gera e valida o dataset de treinamento do FormaisAutoQwen V3."
    )
    parser.add_argument(
        "--output-dir",
        type=Path,
        default=RAIZ_IMPLEMENTACAO / "data" / "v3",
        help="Diretório de saída para train/val/test JSONL e relatórios.",
    )
    parser.add_argument("--seed", type=int, default=42, help="Semente determinística para divisão.")
    args = parser.parse_args()
    return executar_pipeline(pasta_saida=args.output_dir, seed=args.seed)


if __name__ == "__main__":
    raise SystemExit(main())
