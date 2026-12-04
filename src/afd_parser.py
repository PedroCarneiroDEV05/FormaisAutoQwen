"""Conversores de entrada textual e JSON para EspecificacaoAFD."""

from __future__ import annotations

import json
import re
from pathlib import Path
from typing import Any

from .afd_models import EspecificacaoAFD, Transicao


def _dividir_lista(texto: str) -> list[str]:
    limpo = texto.strip()
    if limpo.startswith("{") and limpo.endswith("}"):
        limpo = limpo[1:-1]
    elif limpo.startswith("[") and limpo.endswith("]"):
        limpo = limpo[1:-1]
    if not limpo.strip():
        return []
    return [item.strip() for item in limpo.split(",") if item.strip()]


def parse_afd_de_dict(dados: dict[str, Any]) -> EspecificacaoAFD:
    """Converte um dicionário Python/JSON em EspecificacaoAFD.

    Formatos aceitos para 'transicoes':
    - Lista de objetos: [{"origem": "q0", "simbolo": "0", "destino": "q0"}, ...]
    - Lista de tuplas/listas: [["q0", "0", "q0"], ...]
    - Dicionário aninhado: {"q0": {"0": "q0", "1": "q1"}}
    - Dicionário com chave "q0,0": {"q0,0": "q0"}
    """
    estados = [str(e).strip() for e in dados.get("estados", dados.get("Q", []))]
    alfabeto = [str(a).strip() for a in dados.get("alfabeto", dados.get("Sigma", dados.get("Σ", [])))]
    estado_inicial = str(dados.get("estado_inicial", dados.get("q0", ""))).strip()
    estados_finais = [str(f).strip() for f in dados.get("estados_finais", dados.get("F", []))]
    nome = str(dados.get("nome", "AFD")).strip() or "AFD"

    bruto_trans = dados.get("transicoes", dados.get("delta", dados.get("δ", [])))
    transicoes: list[Transicao] = []

    if isinstance(bruto_trans, list):
        for item in bruto_trans:
            if isinstance(item, dict):
                transicoes.append(
                    Transicao(
                        origem=str(item.get("origem", "")).strip(),
                        simbolo=str(item.get("simbolo", "")).strip(),
                        destino=str(item.get("destino", "")).strip(),
                    )
                )
            elif isinstance(item, (list, tuple)) and len(item) == 3:
                transicoes.append(
                    Transicao(
                        origem=str(item[0]).strip(),
                        simbolo=str(item[1]).strip(),
                        destino=str(item[2]).strip(),
                    )
                )
            else:
                raise ValueError(f"Formato de transição inválido na lista: {item!r}")
    elif isinstance(bruto_trans, dict):
        for chave, valor in bruto_trans.items():
            if isinstance(valor, dict):
                for simb, dest in valor.items():
                    if isinstance(dest, list):
                        for d in dest:
                            transicoes.append(Transicao(str(chave).strip(), str(simb).strip(), str(d).strip()))
                    else:
                        transicoes.append(Transicao(str(chave).strip(), str(simb).strip(), str(dest).strip()))
            else:
                partes = [p.strip() for p in str(chave).split(",")]
                if len(partes) != 2:
                    raise ValueError(f"Chave de transição inválida '{chave}'. Use 'estado,simbolo'.")
                if isinstance(valor, list):
                    for d in valor:
                        transicoes.append(Transicao(partes[0], partes[1], str(d).strip()))
                else:
                    transicoes.append(Transicao(partes[0], partes[1], str(valor).strip()))
    else:
        raise ValueError("O campo 'transicoes' deve ser uma lista ou dicionário.")

    return EspecificacaoAFD(
        estados=estados,
        alfabeto=alfabeto,
        transicoes=transicoes,
        estado_inicial=estado_inicial,
        estados_finais=estados_finais,
        nome=nome,
    )


def parse_afd_de_json(texto_json: str) -> EspecificacaoAFD:
    """Lê uma string JSON e retorna EspecificacaoAFD."""
    dados = json.loads(texto_json)
    if not isinstance(dados, dict):
        raise ValueError("O JSON do AFD deve ser um objeto com estados, alfabeto, transicoes, estado_inicial e estados_finais.")
    return parse_afd_de_dict(dados)


def carregar_afd_de_arquivo(caminho: str | Path) -> EspecificacaoAFD:
    """Carrega especificação de AFD a partir de um arquivo JSON ou texto estruturado."""
    conteudo = Path(caminho).read_text(encoding="utf-8")
    if Path(caminho).suffix.lower() == ".json" or conteudo.lstrip().startswith("{"):
        return parse_afd_de_json(conteudo)
    return parse_afd_de_texto(conteudo)


_RE_DELTA = re.compile(
    r"^(?:δ|delta)?\s*\(\s*([^,()]+?)\s*,\s*([^,()]*?)\s*\)\s*(?:=|->|→)\s*(.+)$",
    re.IGNORECASE,
)
_RE_SETA = re.compile(r"^([^,\s]+)\s*,\s*(.*?)\s*(?:->|→|=)\s*(.+)$")


def parse_afd_de_texto(texto: str) -> EspecificacaoAFD:
    """Faz o parsing de uma descrição textual didática de AFD.

    Exemplo aceito:
        Q = {q0, q1}
        Sigma = {0, 1}
        q0 = q0
        F = {q1}
        delta(q0, 0) = q0
        delta(q0, 1) = q1
        q1, 0 -> q0
        q1, 1 -> q1
    """
    estados: list[str] = []
    alfabeto: list[str] = []
    estado_inicial = ""
    estados_finais: list[str] = []
    transicoes: list[Transicao] = []
    nome = "AFD"

    for num_linha, linha_bruta in enumerate(texto.splitlines(), start=1):
        linha = linha_bruta.strip()
        if not linha or linha.startswith("#"):
            continue

        m_delta = _RE_DELTA.match(linha)
        if m_delta:
            orig, simb, dest = m_delta.group(1).strip(), m_delta.group(2).strip(), m_delta.group(3).strip()
            transicoes.append(Transicao(origem=orig, simbolo=simb, destino=dest))
            continue

        m_seta = _RE_SETA.match(linha)
        if m_seta:
            orig, simb, dest = m_seta.group(1).strip(), m_seta.group(2).strip(), m_seta.group(3).strip()
            transicoes.append(Transicao(origem=orig, simbolo=simb, destino=dest))
            continue

        if "=" in linha or ":" in linha:
            sep = "=" if "=" in linha else ":"
            chave, valor = linha.split(sep, 1)
            chave_norm = chave.strip().lower()
            valor_limpo = valor.strip()

            if chave_norm in {"nome", "name"}:
                nome = valor_limpo
            elif chave_norm in {"q", "estados", "states"}:
                estados = _dividir_lista(valor_limpo)
            elif chave_norm in {"sigma", "σ", "alfabeto", "alphabet"}:
                alfabeto = _dividir_lista(valor_limpo)
            elif chave_norm in {"q0", "inicial", "estado_inicial", "initial"}:
                estado_inicial = valor_limpo
            elif chave_norm in {"f", "finais", "estados_finais", "final"}:
                estados_finais = _dividir_lista(valor_limpo)
            elif chave_norm in {"transicoes", "transições", "delta", "δ"}:
                continue
            else:
                raise ValueError(f"Linha {num_linha} não reconhecida: '{linha}'")
            continue

        raise ValueError(f"Linha {num_linha} não reconhecida: '{linha}'")

    return EspecificacaoAFD(
        estados=estados,
        alfabeto=alfabeto,
        transicoes=transicoes,
        estado_inicial=estado_inicial,
        estados_finais=estados_finais,
        nome=nome,
    )
