"""Estruturas de dados formais para representação, validação e simulação de AFDs."""

from __future__ import annotations

from dataclasses import dataclass, field


@dataclass(frozen=True)
class Transicao:
    """Representa uma transição bruta declarada na forma δ(origem, simbolo) = destino."""

    origem: str
    simbolo: str
    destino: str


@dataclass(frozen=True)
class ProblemaEstrutural:
    """Representa um erro ou aviso encontrado durante a validação estrutural de um AFD."""

    codigo: str
    severidade: str  # "erro" ou "aviso"
    mensagem: str
    detalhes: dict[str, object] = field(default_factory=dict)


@dataclass
class EspecificacaoAFD:
    """Representação bruta da quíntupla (Q, Σ, δ, q0, F) antes da validação formal."""

    estados: list[str]
    alfabeto: list[str]
    transicoes: list[Transicao]
    estado_inicial: str
    estados_finais: list[str]
    nome: str = "AFD"


@dataclass
class ResultadoValidacao:
    """Resultado completo da validação estrutural de uma especificação de AFD."""

    valido_como_afd: bool
    deterministico: bool
    completo: bool
    erros: list[ProblemaEstrutural] = field(default_factory=list)
    avisos: list[ProblemaEstrutural] = field(default_factory=list)
    transicoes_ausentes: list[tuple[str, str]] = field(default_factory=list)
    conflitos_nao_deterministicos: dict[tuple[str, str], list[str]] = field(default_factory=dict)
    estados_inalcancaveis: list[str] = field(default_factory=list)
    estados_finais_validos: list[str] = field(default_factory=list)

    def resumo_didatico(self) -> str:
        """Gera um relatório didático em português sobre a validade estrutural do AFD."""
        linhas = []
        status = "AFD VÁLIDO E COMPLETO" if (self.valido_como_afd and self.completo) else (
            "AFD DETERMINÍSTICO INCOMPLETO" if self.valido_como_afd else "ESPECIFICAÇÃO INVÁLIDA PARA AFD"
        )
        linhas.append(f"Diagnóstico: {status}")
        linhas.append(f"- Determinístico: {'Sim' if self.deterministico else 'Não'}")
        linhas.append(f"- Completo: {'Sim' if self.completo else 'Não'}")
        linhas.append(
            f"- Estados finais reconhecidos: {', '.join(self.estados_finais_validos) if self.estados_finais_validos else '(nenhum)'}"
        )

        if self.erros:
            linhas.append("\nErros estruturais encontrados:")
            for idx, err in enumerate(self.erros, start=1):
                linhas.append(f"  {idx}. [{err.codigo}] {err.mensagem}")

        if self.avisos:
            linhas.append("\nAvisos didáticos:")
            for idx, av in enumerate(self.avisos, start=1):
                linhas.append(f"  {idx}. [{av.codigo}] {av.mensagem}")

        if not self.erros and not self.avisos:
            linhas.append("\nNenhum erro ou aviso estrutural encontrado.")

        return "\n".join(linhas)


@dataclass(frozen=True)
class PassoSimulacao:
    """Registra um passo individual da leitura de um símbolo no AFD."""

    passo: int
    simbolo: str
    estado_origem: str
    estado_destino: str


@dataclass
class ResultadoSimulacao:
    """Resultado completo da simulação de uma palavra sobre um AFD."""

    sucesso_execucao: bool
    palavra_original: str
    palavra_normalizada: str
    aceita: bool
    estado_inicial: str
    estado_final_alcancado: str | None
    estados_finais: list[str]
    passos: list[PassoSimulacao] = field(default_factory=list)
    erro: str | None = None

    def explicacao_didatica(self) -> str:
        """Gera explicação passo a passo em português da simulação da palavra."""
        exibicao = "ε (palavra vazia)" if self.palavra_normalizada == "" else f"'{self.palavra_normalizada}'"

        if not self.sucesso_execucao:
            linhas = [f"Não foi possível simular a palavra {exibicao}."]
            if self.passos:
                linhas.append("Percurso realizado até a falha:")
                for p in self.passos:
                    linhas.append(f"  {p.passo}. δ({p.estado_origem}, {p.simbolo}) = {p.estado_destino}")
            if self.erro:
                linhas.append(f"Motivo: {self.erro}")
            return "\n".join(linhas)

        linhas = [
            f"Simulação da palavra {exibicao}:",
            f"- Estado inicial: {self.estado_inicial}",
            f"- Conjunto de estados finais (F): {{{', '.join(self.estados_finais)}}}"
            if self.estados_finais
            else "- Conjunto de estados finais (F): ∅ (vazio)",
        ]

        if not self.passos:
            linhas.append("- Nenhum símbolo consumido (palavra vazia permanece no estado inicial).")
        else:
            linhas.append("- Transições executadas:")
            for p in self.passos:
                linhas.append(f"  {p.passo}. Lendo '{p.simbolo}': δ({p.estado_origem}, {p.simbolo}) = {p.estado_destino}")

        veredito = "ACEITA" if self.aceita else "REJEITADA"
        pertence = "pertence" if self.aceita else "não pertence"
        linhas.append(
            f"- Estado alcançado ao final: {self.estado_final_alcancado} ({pertence} a F)."
        )
        linhas.append(f"Conclusão: a palavra {exibicao} foi {veredito}.")
        return "\n".join(linhas)
