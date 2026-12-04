"""Ponto de entrada principal da aplicação FormaisAutoQwen V3."""

from __future__ import annotations

import argparse
import json
from pathlib import Path

from src.cli import executar_cli
from src.qwen_client import QwenConfig
from src.tutor import TutorAFD
from src.web_ui import executar_web_ui


def _carregar_config(caminho_config: Path | None, args: argparse.Namespace) -> QwenConfig:
    dados: dict[str, object] = {}
    if caminho_config and caminho_config.is_file():
        dados = json.loads(caminho_config.read_text(encoding="utf-8"))

    return QwenConfig(
        base_model_id=str(args.base_model or dados.get("base_model_id", "Qwen/Qwen3-0.6B")),
        adapter_path=args.adapter if args.adapter is not None else dados.get("adapter_path"),
        max_new_tokens=int(dados.get("max_new_tokens", 768)),
        temperature=float(dados.get("temperature", 0.0)),
        do_sample=bool(dados.get("do_sample", False)),
        enable_thinking=bool(dados.get("enable_thinking", False)),
        local_files_only=bool(dados.get("local_files_only", False)),
    )


def construir_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description="FormaisAutoQwen V3 — Tutor de Autômatos Finitos Determinísticos (AFD)"
    )
    parser.add_argument(
        "--config",
        type=Path,
        default=Path("configs/default_config.json"),
        help="Caminho para arquivo JSON de configuração do modelo.",
    )
    parser.add_argument("--base-model", type=str, default=None, help="ID ou caminho do modelo-base.")
    parser.add_argument("--adapter", type=str, default=None, help="Caminho para adaptador LoRA opcional.")
    parser.add_argument(
        "--carregar-llm",
        action="store_true",
        help="Tenta carregar o Qwen3-0.6B (+ LoRA) na inicialização.",
    )
    parser.add_argument(
        "--web",
        action="store_true",
        help="Inicia a interface Web local em vez do modo CLI.",
    )
    parser.add_argument("--host", type=str, default="127.0.0.1", help="Host do servidor Web.")
    parser.add_argument("--port", type=int, default=7860, help="Porta do servidor Web.")
    parser.add_argument(
        "--arquivo",
        type=Path,
        default=None,
        help="Carrega e valida um AFD de arquivo antes de abrir a interface (ou no modo lote).",
    )
    parser.add_argument(
        "--testar",
        nargs="*",
        default=None,
        help="Simula uma ou mais palavras no AFD informado em --arquivo e encerra.",
    )
    return parser


def main() -> int:
    parser = construir_parser()
    args = parser.parse_args()

    config = _carregar_config(args.config, args)
    tutor = TutorAFD(qwen_config=config)

    if args.carregar_llm:
        try:
            st = tutor.carregar_modelo_llm()
            print(f"[LLM] {st.mensagem}")
        except Exception as exc:
            print(f"[Aviso LLM] {exc}")
            print("Continuando em modo simbólico offline.")

    if args.arquivo is not None:
        validacao = tutor.carregar_afd_arquivo(args.arquivo)
        print(validacao.resumo_didatico())
        if args.testar is not None:
            print()
            for palavra in args.testar:
                palavra_real = "" if palavra == '""' else palavra
                try:
                    res = tutor.simular_palavra(palavra_real)
                    print(res.explicacao_didatica())
                    print("-" * 40)
                except Exception as exc:
                    print(f"Erro ao simular '{palavra}': {exc}")
            return 0 if validacao.valido_como_afd else 1

    if args.web:
        executar_web_ui(tutor, host=args.host, port=args.port)
        return 0

    executar_cli(tutor)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
