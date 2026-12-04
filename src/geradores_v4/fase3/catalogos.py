"""Catalogos deterministicos da Fase 3.

Decisoes registradas em docs/decisoes_v4_fase3.md:

* V0 e a realizacao-base; V1-V4 sao atributos/configuracoes, nao multiplicadores.
* T1-T4 produzem AFDs derivados com proveniencia propria, sem alterar 96/112.
* Cada familia liberada tem 12 instancias regulares e 1 instancia-pai EQ.
* As 24 instancias reservadas sao conceituais e nunca constroem AFD.
"""

from __future__ import annotations

from dataclasses import dataclass
from itertools import product
from typing import Any, Iterable

from src.verificadores_v4 import AFDCanonico

from ..builders import construir_com_proveniencia
from ..families import obter_familia
from ..metadata import Proveniencia
from ..params import ParametrosSemanticos, garantir_parametros
from ..transforms import aplicar_transformacao

FAMILIAS_LIBERADAS: tuple[str, ...] = (
    "F01", "F02", "F04", "F05", "F06", "F07", "F08", "F09",
)
FAMILIAS_RESERVADAS: tuple[str, ...] = ("F03", "F10", "F11", "F12")

ALFABETOS: tuple[tuple[str, ...], ...] = (
    ("0", "1"),
    ("a", "b"),
    ("a", "b", "c"),
    ("x", "y"),
    ("p", "q", "r"),
)


@dataclass(frozen=True)
class InstanciaCatalogo:
    """Instancia semantica catalogada, com papel explicito."""

    family_id: str
    alphabet: tuple[str, ...]
    values: dict[str, Any]
    instance_id: str
    definicao_semantica: str
    papel: str  # regular | eq_parent | conceitual | aux_erro

    def parametros(self) -> ParametrosSemanticos:
        return ParametrosSemanticos(self.family_id, self.alphabet, dict(self.values))


@dataclass(frozen=True)
class Realizacao:
    """AFD concreto catalogado, com identificadores e split."""

    realization_id: str
    instance_id: str
    family_id: str
    natureza: str  # regular | eq
    variant_id: str
    transformation_id: str | None
    afd: AFDCanonico
    proveniencia: Proveniencia
    source_ids: tuple[str, ...]
    split: str = ""


def _instancia(
    family_id: str,
    alphabet: tuple[str, ...],
    values: dict[str, Any],
    papel: str,
) -> InstanciaCatalogo:
    parametros = ParametrosSemanticos(family_id, alphabet, dict(values))
    if papel != "conceitual":
        garantir_parametros(parametros)
    return InstanciaCatalogo(
        family_id=family_id,
        alphabet=tuple(alphabet),
        values=dict(values),
        instance_id=parametros.instance_id,
        definicao_semantica=parametros.definicao_semantica,
        papel=papel,
    )


def _dedup(candidatos: Iterable[InstanciaCatalogo]) -> list[InstanciaCatalogo]:
    vistos: set[str] = set()
    unicos: list[InstanciaCatalogo] = []
    for candidato in sorted(candidatos, key=lambda item: item.instance_id):
        if candidato.instance_id in vistos:
            continue
        vistos.add(candidato.instance_id)
        unicos.append(candidato)
    return unicos


def _produto_valores(
    family_id: str, papel: str, combinacoes: Iterable[tuple[tuple[str, ...], dict[str, Any]]]
) -> list[InstanciaCatalogo]:
    return _dedup(
        _instancia(family_id, alphabet, dict(values), papel)
        for alphabet, values in combinacoes
    )


def _candidatos_liberados(family_id: str, papel: str) -> list[InstanciaCatalogo]:
    """Candidatos validos, ordenados por instance_id (que ja e canonico)."""
    if family_id == "F01":
        combinacoes = (
            (alfabeto, {"variant": variante})
            for alfabeto in ALFABETOS
            for variante in ("empty", "sigma_star", "epsilon", "sigma_plus")
        )
    elif family_id in {"F02", "F04"}:
        combinacoes = (
            (alfabeto, {"m": m, "k": k, **({"symbol": simbolo} if family_id == "F04" else {})})
            for alfabeto in ALFABETOS
            for m in (2, 3)
            for k in range(m)
            for simbolo in (sorted(alfabeto) if family_id == "F04" else ("",))
        )
    elif family_id == "F05":
        combinacoes = (
            (alfabeto, {"n": n, "operator": operador, "symbol": simbolo})
            for alfabeto in ALFABETOS
            for n in (1, 2, 3)
            for operador in ("eq", "ge", "le")
            for simbolo in sorted(alfabeto)
        )
    elif family_id in {"F06", "F07", "F08", "F09"}:
        tamanhos = (1, 2, 3) if family_id in {"F06", "F07"} else (2, 3)
        combinacoes = (
            (alfabeto, {"u": "".join(u)})
            for alfabeto in ALFABETOS
            for tamanho in tamanhos
            for u in product(sorted(alfabeto), repeat=tamanho)
        )
    else:
        raise ValueError(f"Familia liberada desconhecida: {family_id}")
    return _produto_valores(family_id, papel, combinacoes)


def _candidatos_reservados(family_id: str) -> list[InstanciaCatalogo]:
    """Parametros conceituais, sem validacao de construtor (Alternativa B)."""
    alfabeto = ("a", "b")
    if family_id == "F03":
        combinacoes = (
            (alfabeto, {"n": n, "operator": operador})
            for n in (2, 3)
            for operador in ("le", "eq", "ge")
        )
    elif family_id == "F10":
        combinacoes = (
            (alfabeto, {"i": i, "direction": direcao, "symbol": simbolo})
            for i in (2, 3)
            for direcao in ("start", "end")
            for simbolo in alfabeto
        )
    elif family_id == "F11":
        combinacoes = (
            (alfabeto, {"u": "".join(u)})
            for tamanho in (2, 3)
            for u in product(alfabeto, repeat=tamanho)
            if len(set(u)) >= 2
        )
    elif family_id == "F12":
        operados = ("F01", "F02", "F04", "F05")
        combinacoes = (
            (alfabeto, {"operator": operador, "left": esq, "right": dir_})
            for operador in ("and", "or", "not")
            for esq in operados
            for dir_ in operados
            if esq != dir_
        )
    else:
        raise ValueError(f"Familia reservada desconhecida: {family_id}")
    return _produto_valores(family_id, "conceitual", combinacoes)[:6]


def catalogo_instancias() -> dict[str, list[InstanciaCatalogo]]:
    """Retorna regular (96), eq_parent (8) e conceitual (24)."""
    regulares: list[InstanciaCatalogo] = []
    pais: list[InstanciaCatalogo] = []
    for family_id in FAMILIAS_LIBERADAS:
        candidatos = _candidatos_liberados(family_id, "regular")
        if len(candidatos) < 13:
            raise RuntimeError(f"{family_id}: candidatos insuficientes")
        selecionados = candidatos[:12]
        for instancia in selecionados:
            regulares.append(instancia)
        pai = candidatos[12]
        pais.append(
            InstanciaCatalogo(
                family_id=pai.family_id,
                alphabet=pai.alphabet,
                values=dict(pai.values),
                instance_id=pai.instance_id,
                definicao_semantica=pai.definicao_semantica,
                papel="eq_parent",
            )
        )
    conceituais: list[InstanciaCatalogo] = []
    for family_id in FAMILIAS_RESERVADAS:
        conceituais.extend(_candidatos_reservados(family_id)[:6])

    if len(regulares) != 96 or len(pais) != 8 or len(conceituais) != 24:
        raise RuntimeError(
            f"Catalogo inconsistente: regulares={len(regulares)}, "
            f"pais={len(pais)}, conceituais={len(conceituais)}"
        )
    if len({item.instance_id for item in regulares + pais + conceituais}) != 128:
        raise RuntimeError("instance_id duplicado no catalogo")
    return {
        "regular": sorted(regulares, key=lambda item: item.instance_id),
        "eq_parent": sorted(pais, key=lambda item: item.instance_id),
        "conceitual": sorted(conceituais, key=lambda item: item.instance_id),
    }


def catalogo_conceituais() -> list[InstanciaCatalogo]:
    return catalogo_instancias()["conceitual"]


def mapa_splits_realizacoes() -> dict[str, str]:
    """5 treino, 3 validacao e 4 teste estrutural por familia."""
    mapa: dict[str, str] = {}
    catalogo = catalogo_instancias()
    for family_id in FAMILIAS_LIBERADAS:
        instancias = sorted(
            (item for item in catalogo["regular"] if item.family_id == family_id),
            key=lambda item: item.instance_id,
        )
        for indice, instancia in enumerate(instancias):
            if indice < 5:
                mapa[instancia.instance_id] = "train"
            elif indice < 8:
                mapa[instancia.instance_id] = "validation"
            else:
                mapa[instancia.instance_id] = "test_structural"
    for instancia in catalogo["eq_parent"]:
        mapa[instancia.instance_id] = "test_structural"
    return mapa


def mapa_splits_fundamentos() -> dict[str, str]:
    """IDs FNDxx -> split, conforme o catalogo aprovado."""
    mapa: dict[str, str] = {}
    for numero in range(1, 13):
        mapa[f"FND{numero:02d}"] = "train"
    for numero in range(13, 17):
        mapa[f"FND{numero:02d}"] = "validation"
    for numero in range(17, 21):
        mapa[f"FND{numero:02d}"] = "test_structural"
    for numero in (21, 23, 24):
        mapa[f"FND{numero:02d}"] = "test_conceptual"
    if len(mapa) != 23 or "FND22" in mapa:
        raise RuntimeError("Mapa de fundamentos inconsistente")
    return mapa


def _realizacao_base(instancia: InstanciaCatalogo, split: str) -> Realizacao:
    afd, prov = construir_com_proveniencia(instancia.parametros())
    return Realizacao(
        realization_id=prov.realization_id,
        instance_id=instancia.instance_id,
        family_id=instancia.family_id,
        natureza="regular",
        variant_id="V0",
        transformation_id=None,
        afd=afd,
        proveniencia=prov,
        source_ids=(instancia.instance_id,),
        split=split,
    )


def _realizacao_eq(instancia: InstanciaCatalogo, split: str) -> tuple[Realizacao, Realizacao]:
    base, prov_base = construir_com_proveniencia(instancia.parametros())
    primeira = Realizacao(
        realization_id=prov_base.realization_id,
        instance_id=instancia.instance_id,
        family_id=instancia.family_id,
        natureza="eq",
        variant_id="V0",
        transformation_id=None,
        afd=base,
        proveniencia=prov_base,
        source_ids=(instancia.instance_id,),
        split=split,
    )
    ultimo_erro: Exception | None = None
    for codigo in ("T3", "T1"):
        try:
            derivado, prov_derivada = aplicar_transformacao(base, codigo)
            equivalente, contra = base.equivale_a(derivado)
            if not equivalente:
                raise RuntimeError(f"{codigo} nao preservou a linguagem: {contra!r}")
        except Exception as exc:  # T3 pode nao ter transicao externa elegivel
            ultimo_erro = exc
            continue
        segunda = Realizacao(
            realization_id=prov_derivada.realization_id,
            instance_id=instancia.instance_id,
            family_id=instancia.family_id,
            natureza="eq",
            variant_id=codigo,
            transformation_id=codigo,
            afd=derivado,
            proveniencia=prov_derivada,
            source_ids=(instancia.instance_id, prov_base.realization_id),
            split=split,
        )
        return primeira, segunda
    raise RuntimeError(
        f"Nenhuma transformacao valida para o par EQ de {instancia.family_id}: {ultimo_erro}"
    )


def catalogo_realizacoes() -> dict[str, list[Realizacao]]:
    """Constroi 96 regulares, 16 EQ e 12 AFDs auxiliares para erros."""
    catalogo = catalogo_instancias()
    splits = mapa_splits_realizacoes()
    regulares = [
        _realizacao_base(item, splits[item.instance_id]) for item in catalogo["regular"]
    ]
    eq: list[Realizacao] = []
    for item in catalogo["eq_parent"]:
        eq.extend(_realizacao_eq(item, splits[item.instance_id]))

    auxiliares: list[Realizacao] = []
    for family_id in FAMILIAS_LIBERADAS:
        candidatos = _candidatos_liberados(family_id, "aux_erro")
        usados = {
            item.instance_id
            for item in catalogo["regular"] + catalogo["eq_parent"]
            if item.family_id == family_id
        }
        livre = next(item for item in candidatos if item.instance_id not in usados)
        afd, prov = construir_com_proveniencia(livre.parametros())
        auxiliares.append(
            Realizacao(
                realization_id=f"ERR_AUX::{prov.realization_id}",
                instance_id=livre.instance_id,
                family_id=family_id,
                natureza="aux_erro",
                variant_id="AUX",
                transformation_id=None,
                afd=afd,
                proveniencia=prov,
                source_ids=(livre.instance_id,),
                split="auxiliar",
            )
        )

    if len(regulares) != 96 or len(eq) != 16 or len(auxiliares) != 8:
        raise RuntimeError(
            f"Realizacoes inconsistentes: {len(regulares)}/{len(eq)}/{len(auxiliares)}"
        )
    return {"regular": regulares, "eq": eq, "aux_erro": auxiliares}


def obter_familia_reservada(codigo: str) -> Any:
    return obter_familia(codigo)
