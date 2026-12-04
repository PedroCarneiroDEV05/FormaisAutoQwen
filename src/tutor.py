"""Orquestrador do tutor de AFDs: combina o motor simbólico com o cliente Qwen opcional."""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

from .afd_engine import AFD, validar_especificacao_afd
from .afd_models import EspecificacaoAFD, ResultadoSimulacao, ResultadoValidacao
from .afd_parser import carregar_afd_de_arquivo, parse_afd_de_json, parse_afd_de_texto
from .qwen_client import QwenConfig, RespostaLLM, StatusModelo, TutorQwenLLM


@dataclass
class RespostaTutor:
    """Resposta consolidada do tutor para a interface (CLI ou Web)."""

    origem: str  # "simbolico" ou "qwen"
    texto: str
    llm_disponivel: bool
    erro: str | None = None


class TutorAFD:
    """Coordena o estado do AFD carregado, validações, simulações e consultas ao LLM."""

    def __init__(self, qwen_config: QwenConfig | None = None) -> None:
        self.qwen = TutorQwenLLM(qwen_config)
        self.especificacao_atual: EspecificacaoAFD | None = None
        self.validacao_atual: ResultadoValidacao | None = None
        self.afd_atual: AFD | None = None
        self.ultima_simulacao: ResultadoSimulacao | None = None
        self.historico_chat: list[dict[str, str]] = []

    def status_modelo(self) -> StatusModelo:
        """Retorna o status atual do backend Qwen3-0.6B/LoRA."""
        return self.qwen.verificar_disponibilidade()

    def carregar_modelo_llm(self) -> StatusModelo:
        """Tenta carregar o modelo Qwen3-0.6B (+ LoRA opcional)."""
        return self.qwen.carregar()

    def carregar_especificacao(self, spec: EspecificacaoAFD) -> ResultadoValidacao:
        """Registra uma especificação de AFD, valida sua estrutura e instancia AFD se válida."""
        self.especificacao_atual = spec
        self.ultima_simulacao = None
        validacao = validar_especificacao_afd(spec)
        self.validacao_atual = validacao

        if validacao.valido_como_afd:
            self.afd_atual = AFD.de_especificacao(spec, exigir_completude=False)
        else:
            self.afd_atual = None

        return validacao

    def carregar_afd_texto(self, texto: str) -> ResultadoValidacao:
        """Faz parse de texto descritivo e valida o AFD."""
        return self.carregar_especificacao(parse_afd_de_texto(texto))

    def carregar_afd_json(self, texto_json: str) -> ResultadoValidacao:
        """Faz parse de JSON e valida o AFD."""
        return self.carregar_especificacao(parse_afd_de_json(texto_json))

    def carregar_afd_arquivo(self, caminho: str | Path) -> ResultadoValidacao:
        """Carrega e valida um AFD a partir de arquivo JSON ou texto."""
        return self.carregar_especificacao(carregar_afd_de_arquivo(caminho))

    def completar_afd_atual(self, nome_poco: str = "q_poco") -> ResultadoValidacao:
        """Completa o AFD atual com um estado poço, caso seja determinístico e incompleto."""
        if self.afd_atual is None:
            raise ValueError(
                "Não há um AFD determinístico válido carregado para completar."
            )
        afd_completo = self.afd_atual.completar_com_estado_poco(nome_poco=nome_poco)
        return self.carregar_especificacao(afd_completo.especificacao)

    def simular_palavra(self, palavra: str) -> ResultadoSimulacao:
        """Simula uma palavra no AFD válido atualmente carregado."""
        if self.afd_atual is None:
            if self.validacao_atual is not None and not self.validacao_atual.valido_como_afd:
                raise ValueError(
                    "O autômato carregado possui erros estruturais e não pode ser simulado como AFD. "
                    "Corrija os erros apontados na validação."
                )
            raise ValueError("Nenhum AFD carregado no momento. Informe um AFD antes de simular.")

        resultado = self.afd_atual.simular(palavra)
        self.ultima_simulacao = resultado
        return resultado

    def gerar_contexto_simbolico(self) -> str | None:
        """Monta um resumo formal do AFD e da última simulação para ancorar o LLM."""
        partes: list[str] = []
        if self.afd_atual is not None:
            partes.append(self.afd_atual.formatar_definicao_formal())
        elif self.especificacao_atual is not None:
            partes.append(
                f"Especificação atual ({self.especificacao_atual.nome}): "
                f"Q={self.especificacao_atual.estados}, "
                f"Σ={self.especificacao_atual.alfabeto}, "
                f"q0={self.especificacao_atual.estado_inicial}, "
                f"F={self.especificacao_atual.estados_finais}"
            )
        if self.validacao_atual is not None:
            partes.append(self.validacao_atual.resumo_didatico())
        if self.ultima_simulacao is not None:
            partes.append(self.ultima_simulacao.explicacao_didatica())
        return "\n\n".join(partes) if partes else None

    def _resposta_simbolica_offline(self, pergunta: str) -> str:
        """Responde de forma honesta e útil usando apenas o motor simbólico quando o LLM não está carregado."""
        p_norm = pergunta.strip().lower()
        status = self.status_modelo()

        if any(termo in p_norm for termo in ("validar", "validação", "erro", "completo", "determin")):
            if self.validacao_atual is not None:
                return (
                    "[Modo Simbólico — Qwen3-0.6B não carregado]\n\n"
                    f"{self.validacao_atual.resumo_didatico()}"
                )

        if any(termo in p_norm for termo in ("atual", "autômato", "automato", "definição", "definicao", "estados finais")):
            if self.afd_atual is not None:
                return (
                    "[Modo Simbólico — Qwen3-0.6B não carregado]\n\n"
                    f"{self.afd_atual.formatar_definicao_formal()}"
                )

        if any(termo in p_norm for termo in ("simula", "palavra", "última", "ultima")) and self.ultima_simulacao is not None:
            return (
                "[Modo Simbólico — Qwen3-0.6B não carregado]\n\n"
                f"{self.ultima_simulacao.explicacao_didatica()}"
            )

        resumo_contexto = ""
        if self.validacao_atual is not None:
            resumo_contexto = f"\n\nResumo do AFD atualmente carregado:\n{self.validacao_atual.resumo_didatico()}"

        return (
            "[Modo Simbólico Offline — Modelo de linguagem Qwen3-0.6B não carregado]\n"
            f"Motivo: {status.mensagem}\n\n"
            "O motor simbólico está ativo para:\n"
            "- Validar quíntuplas, determinismo, completude, estados finais e erros estruturais;\n"
            "- Completar AFDs com estado poço;\n"
            "- Simular palavras (incluindo palavra vazia ε) com rastreamento passo a passo.\n\n"
            "Para respostas abertas em linguagem natural via Qwen3-0.6B (+ LoRA opcional), "
            "instale as dependências de LLM listadas em 'requirements.txt' e carregue o modelo."
            f"{resumo_contexto}"
        )

    def perguntar(self, pergunta: str) -> RespostaTutor:
        """Envia uma pergunta ao tutor (usa Qwen se carregado; caso contrário, fallback simbólico)."""
        pergunta_limpa = pergunta.strip()
        if not pergunta_limpa:
            return RespostaTutor(
                origem="simbolico",
                texto="Informe uma pergunta ou comando para o tutor.",
                llm_disponivel=self.qwen.esta_carregado,
            )

        if self.qwen.esta_carregado:
            contexto = self.gerar_contexto_simbolico()
            resp: RespostaLLM = self.qwen.responder(
                pergunta=pergunta_limpa,
                contexto_afd=contexto,
                historico=self.historico_chat[-6:],
            )
            if resp.sucesso:
                self.historico_chat.append({"role": "user", "content": pergunta_limpa})
                self.historico_chat.append({"role": "assistant", "content": resp.texto})
                return RespostaTutor(
                    origem="qwen",
                    texto=resp.texto,
                    llm_disponivel=True,
                )
            return RespostaTutor(
                origem="simbolico",
                texto=self._resposta_simbolica_offline(pergunta_limpa),
                llm_disponivel=False,
                erro=resp.erro,
            )

        return RespostaTutor(
            origem="simbolico",
            texto=self._resposta_simbolica_offline(pergunta_limpa),
            llm_disponivel=False,
        )
