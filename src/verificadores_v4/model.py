"""Representacao canonica e imutavel de AFDs totais e parciais."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Iterable

from .schema import validar_documento


class ErroRepresentacao(ValueError):
    """Erro ao converter um documento em AFD canonico."""


@dataclass(frozen=True)
class PassoSimulacao:
    origem: str
    simbolo: str
    destino: str
    indice: int


@dataclass(frozen=True)
class SimulacaoResultado:
    palavra: str
    aceita: bool
    estados: tuple[str, ...]
    passos: tuple[PassoSimulacao, ...]
    usou_sumidouro: bool


@dataclass(frozen=True)
class AFDCanonico:
    """AFD canonico. Instancias sao imutaveis; normalizacao retorna novo objeto."""

    spec_id: str
    kind: str
    convention: str
    Q: tuple[str, ...]
    Sigma: tuple[str, ...]
    q0: str
    F: frozenset[str]
    delta: dict[tuple[str, str], str]
    epsilon_transitions: tuple[tuple[str, str], ...] = ()
    claimed_language: dict[str, Any] | None = None
    claimed_transition_count: int | None = None
    explanation_requirements: tuple[str, ...] = ()
    documento_original: dict[str, Any] = field(default_factory=dict, repr=False)
    sumidouro: str | None = None
    normalizado_de: str | None = None

    @classmethod
    def from_documento(
        cls, documento: dict[str, Any], *, exigir_valido: bool = True
    ) -> "AFDCanonico":
        erros = validar_documento(documento)
        if erros:
            raise ErroRepresentacao("; ".join(erros))
        if exigir_valido and documento["kind"] == "invalid_structure":
            raise ErroRepresentacao(
                "Estrutura marcada como invalida nao pode gerar AFD canonico para simulacao"
            )
        Q0 = documento["Q0"]
        if len(Q0) != 1:
            raise ErroRepresentacao("AFD canonico exige exatamente um estado inicial")

        delta: dict[tuple[str, str], str] = {}
        for transicao in documento["delta"]:
            par = (transicao["from"], transicao["symbol"])
            if par in delta:
                raise ErroRepresentacao(f"Transicao duplicada: {par}")
            delta[par] = transicao["to"]

        return cls(
            spec_id=documento["spec_id"],
            kind=documento["kind"],
            convention=documento["convention"],
            Q=tuple(documento["Q"]),
            Sigma=tuple(documento["Sigma"]),
            q0=Q0[0],
            F=frozenset(documento["F"]),
            delta=delta,
            epsilon_transitions=tuple(
                (t["from"], t["to"]) for t in documento["epsilon_transitions"]
            ),
            claimed_language=documento.get("claimed_language"),
            claimed_transition_count=documento.get("claimed_transition_count"),
            explanation_requirements=tuple(documento.get("explanation_requirements", [])),
            documento_original=json_copy(documento),
        )

    def normalizar(self) -> "AFDCanonico":
        """Retorna um AFD total. Nao altera o documento de origem."""
        if self.convention == "total":
            return self
        nome = escolher_nome_sumidouro(self.Q)
        novo_delta = dict(self.delta)
        for estado in self.Q:
            for simbolo in self.Sigma:
                if (estado, simbolo) not in novo_delta:
                    novo_delta[(estado, simbolo)] = nome
        for simbolo in self.Sigma:
            novo_delta[(nome, simbolo)] = nome
        return AFDCanonico(
            spec_id=self.spec_id,
            kind="afd_valid",
            convention="total",
            Q=self.Q + (nome,),
            Sigma=self.Sigma,
            q0=self.q0,
            F=self.F,
            delta=novo_delta,
            epsilon_transitions=self.epsilon_transitions,
            claimed_language=self.claimed_language,
            claimed_transition_count=self.claimed_transition_count,
            explanation_requirements=self.explanation_requirements,
            documento_original=self.documento_original,
            sumidouro=nome,
            normalizado_de=self.spec_id,
        )

    def passo(self, estado: str, simbolo: str) -> str | None:
        """Consulta a transicao no AFD normalizado."""
        return self.normalizar().delta.get((estado, simbolo))

    def simular(self, palavra: str) -> SimulacaoResultado:
        """Simula uma palavra com simbolos de Sigma. epsilon consome zero simbolos."""
        if not isinstance(palavra, str):
            raise ErroRepresentacao("Palavra deve ser string")
        if palavra == "":
            return SimulacaoResultado(
                palavra="",
                aceita=self.q0 in self.F,
                estados=(self.q0,),
                passos=(),
                usou_sumidouro=False,
            )

        norm = self.normalizar()
        atual = norm.q0
        estados = [atual]
        passos: list[PassoSimulacao] = []
        usou_sumidouro = False
        for indice, simbolo in enumerate(palavra):
            if simbolo not in norm.Sigma:
                raise ErroRepresentacao(
                    f"Simbolo '{simbolo}' da palavra nao pertence a Sigma"
                )
            destino = norm.delta.get((atual, simbolo))
            if destino is None:
                raise ErroRepresentacao(
                    f"Transicao ausente apos normalizacao: ({atual}, {simbolo})"
                )
            passos.append(PassoSimulacao(atual, simbolo, destino, indice))
            estados.append(destino)
            atual = destino
            usou_sumidouro = usou_sumidouro or (
                norm.sumidouro is not None and destino == norm.sumidouro
            )
        return SimulacaoResultado(
            palavra=palavra,
            aceita=atual in norm.F,
            estados=tuple(estados),
            passos=tuple(passos),
            usou_sumidouro=usou_sumidouro,
        )

    def alcance_original(self) -> set[str]:
        """Estados alcancaveis sem completar transicoes ausentes."""
        visitados = {self.q0}
        fila = [self.q0]
        while fila:
            atual = fila.pop(0)
            for simbolo in self.Sigma:
                destino = self.delta.get((atual, simbolo))
                if destino is not None and destino not in visitados:
                    visitados.add(destino)
                    fila.append(destino)
        return visitados

    def estados_inalcancaveis(self) -> set[str]:
        return set(self.Q) - self.alcance_original()

    def pares_ausentes(self) -> list[tuple[str, str]]:
        return [
            (estado, simbolo)
            for estado in self.Q
            for simbolo in self.Sigma
            if (estado, simbolo) not in self.delta
        ]

    def pares_ausentes_alcancaveis(self) -> list[tuple[str, str]]:
        alcance = self.alcance_original()
        return [par for par in self.pares_ausentes() if par[0] in alcance]

    def equivale_a(self, outro: "AFDCanonico") -> tuple[bool, str | None]:
        from .equivalence import afds_equivalentes

        return afds_equivalentes(self, outro)


def escolher_nome_sumidouro(estados: Iterable[str]) -> str:
    """Nome deterministico que nao colide com estados existentes."""
    existentes = set(estados)
    if "q_poco" not in existentes:
        return "q_poco"
    indice = 1
    while f"q_poco_{indice}" in existentes:
        indice += 1
    return f"q_poco_{indice}"


def json_copy(valor: Any) -> Any:
    """Copia rasa segura para estruturas JSON simples."""
    if isinstance(valor, dict):
        return {chave: json_copy(item) for chave, item in valor.items()}
    if isinstance(valor, list):
        return [json_copy(item) for item in valor]
    return valor
