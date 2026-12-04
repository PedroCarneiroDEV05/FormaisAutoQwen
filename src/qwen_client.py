"""Integração opcional com o modelo-base Qwen/Qwen3-0.6B e adaptadores LoRA (PEFT)."""

from __future__ import annotations

import importlib.util
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

SYSTEM_PROMPT_TUTOR_AFD = (
    "Você é um tutor didático especialista em Linguagens Formais e Autômatos Finitos "
    "Determinísticos (AFD). Responda sempre em português claro, objetivo e matematicamente "
    "rigoroso. Ao explicar, construir, simular ou validar um AFD, utilize a definição formal "
    "M = (Q, Σ, δ, q0, F), mantenha consistência entre estados, alfabeto e transições, "
    "diferencie claramente estado inicial, estados finais e símbolos do alfabeto, e jamais "
    "invente transições não especificadas. Quando um contexto validado pelo motor simbólico "
    "for fornecido, use-o como referência exata."
)


class ModeloIndisponivelError(RuntimeError):
    """Erro levantado quando o backend Qwen/LoRA não pode ser carregado ou utilizado."""


@dataclass
class QwenConfig:
    """Configurações de carregamento e geração do Qwen3-0.6B com LoRA opcional."""

    base_model_id: str = "Qwen/Qwen3-0.6B"
    adapter_path: str | None = None
    device: str = "auto"
    torch_dtype: str = "auto"
    max_new_tokens: int = 768
    temperature: float = 0.0
    do_sample: bool = False
    enable_thinking: bool = False
    local_files_only: bool = False
    system_prompt: str = SYSTEM_PROMPT_TUTOR_AFD


@dataclass
class StatusModelo:
    """Diagnóstico da disponibilidade de bibliotecas, GPU e adaptador LoRA."""

    dependencias_instaladas: dict[str, bool] = field(default_factory=dict)
    pronto_para_carregar: bool = False
    cuda_disponivel: bool = False
    dispositivo_detectado: str = "cpu"
    modelo_carregado: bool = False
    adaptador_configurado: str | None = None
    adaptador_valido: bool | None = None
    mensagem: str = ""


@dataclass
class RespostaLLM:
    """Resposta estruturada retornada pelo cliente Qwen."""

    sucesso: bool
    texto: str
    modelo_utilizado: str
    adaptador_utilizado: str | None = None
    erro: str | None = None


def validar_diretorio_adaptador(adapter_path: str | Path) -> tuple[bool, str]:
    """Verifica se o caminho informado contém os arquivos mínimos de um adaptador PEFT/LoRA."""
    caminho = Path(adapter_path)
    if not caminho.exists() or not caminho.is_dir():
        return False, f"Diretório do adaptador não encontrado: {caminho}"

    config_ok = (caminho / "adapter_config.json").is_file()
    pesos_ok = (
        (caminho / "adapter_model.safetensors").is_file()
        or (caminho / "adapter_model.bin").is_file()
    )
    if not config_ok:
        return False, f"Arquivo 'adapter_config.json' ausente em {caminho}"
    if not pesos_ok:
        return False, f"Arquivo de pesos ('adapter_model.safetensors' ou '.bin') ausente em {caminho}"
    return True, f"Adaptador LoRA válido encontrado em {caminho}"


class TutorQwenLLM:
    """Cliente opcional para inferência didática com Qwen3-0.6B e adaptador LoRA."""

    def __init__(self, config: QwenConfig | None = None) -> None:
        self.config = config or QwenConfig()
        self._tokenizer: Any = None
        self._model: Any = None
        self._device_efetivo: str = "cpu"

    @property
    def esta_carregado(self) -> bool:
        """Indica se o modelo e o tokenizer estão carregados em memória."""
        return self._model is not None and self._tokenizer is not None

    def verificar_disponibilidade(self) -> StatusModelo:
        """Verifica se PyTorch, Transformers, PEFT e eventual adaptador LoRA estão disponíveis."""
        pacotes = ["torch", "transformers", "peft", "accelerate", "safetensors"]
        instalados = {pkg: importlib.util.find_spec(pkg) is not None for pkg in pacotes}
        obrigatorios_ok = instalados["torch"] and instalados["transformers"]
        lora_ok = instalados["peft"]

        cuda_disponivel = False
        dispositivo = "cpu"
        if instalados["torch"]:
            import torch  # noqa: PLC0415

            cuda_disponivel = bool(torch.cuda.is_available())
            dispositivo = torch.cuda.get_device_name(0) if cuda_disponivel else "cpu"

        adaptador_valido: bool | None = None
        msg_adaptador = ""
        if self.config.adapter_path:
            adaptador_valido, msg_adaptador = validar_diretorio_adaptador(self.config.adapter_path)

        pronto = obrigatorios_ok and (self.config.adapter_path is None or (lora_ok and bool(adaptador_valido)))

        if not obrigatorios_ok:
            faltantes = [p for p in ("torch", "transformers") if not instalados[p]]
            mensagem = (
                f"Bibliotecas de LLM ausentes no ambiente atual: {', '.join(faltantes)}. "
                "O motor simbólico continua operando normalmente no modo offline."
            )
        elif self.config.adapter_path and not lora_ok:
            mensagem = "Adaptador LoRA configurado, mas a biblioteca 'peft' não está instalada."
        elif self.config.adapter_path and not adaptador_valido:
            mensagem = msg_adaptador
        elif self.esta_carregado:
            mensagem = f"Modelo {self.config.base_model_id} carregado em {self._device_efetivo}."
        else:
            mensagem = (
                f"Ambiente pronto para carregar {self.config.base_model_id} "
                f"(dispositivo detectado: {dispositivo})."
            )

        return StatusModelo(
            dependencias_instaladas=instalados,
            pronto_para_carregar=pronto,
            cuda_disponivel=cuda_disponivel,
            dispositivo_detectado=dispositivo,
            modelo_carregado=self.esta_carregado,
            adaptador_configurado=self.config.adapter_path,
            adaptador_valido=adaptador_valido,
            mensagem=mensagem,
        )

    def carregar(self) -> StatusModelo:
        """Carrega o modelo-base Qwen/Qwen3-0.6B e aplica o adaptador LoRA, se configurado."""
        status = self.verificar_disponibilidade()
        if not status.pronto_para_carregar:
            raise ModeloIndisponivelError(status.mensagem)

        import torch  # noqa: PLC0415
        from transformers import AutoModelForCausalLM, AutoTokenizer  # noqa: PLC0415

        if self.config.torch_dtype == "auto":
            if torch.cuda.is_available():
                dtype = torch.bfloat16 if torch.cuda.is_bf16_supported() else torch.float16
            else:
                dtype = torch.float32
        else:
            dtype = getattr(torch, self.config.torch_dtype, torch.float32)

        tokenizer = AutoTokenizer.from_pretrained(
            self.config.base_model_id,
            local_files_only=self.config.local_files_only,
        )
        if tokenizer.pad_token is None and tokenizer.eos_token is not None:
            tokenizer.pad_token = tokenizer.eos_token

        kwargs_modelo: dict[str, Any] = {
            "torch_dtype": dtype,
            "local_files_only": self.config.local_files_only,
        }
        if self.config.device == "auto" and torch.cuda.is_available():
            kwargs_modelo["device_map"] = "auto"

        model = AutoModelForCausalLM.from_pretrained(
            self.config.base_model_id,
            **kwargs_modelo,
        )

        if self.config.adapter_path:
            from peft import PeftModel  # noqa: PLC0415

            model = PeftModel.from_pretrained(
                model,
                self.config.adapter_path,
                is_trainable=False,
            )

        if "device_map" not in kwargs_modelo:
            alvo = self.config.device if self.config.device != "auto" else (
                "cuda" if torch.cuda.is_available() else "cpu"
            )
            model = model.to(alvo)
            self._device_efetivo = alvo
        else:
            self._device_efetivo = str(next(model.parameters()).device)

        model.eval()
        self._tokenizer = tokenizer
        self._model = model
        return self.verificar_disponibilidade()

    def descarregar(self) -> None:
        """Libera referências em memória para o modelo e tokenizer."""
        self._model = None
        self._tokenizer = None

    def _montar_mensagens(
        self,
        pergunta: str,
        contexto_afd: str | None = None,
        historico: list[dict[str, str]] | None = None,
    ) -> list[dict[str, str]]:
        mensagens: list[dict[str, str]] = [{"role": "system", "content": self.config.system_prompt}]
        if contexto_afd:
            mensagens.append(
                {
                    "role": "system",
                    "content": (
                        "Contexto formal verificado pelo motor simbólico de AFD:\n"
                        f"{contexto_afd}"
                    ),
                }
            )
        if historico:
            for item in historico:
                if item.get("role") in {"user", "assistant"} and item.get("content"):
                    mensagens.append({"role": item["role"], "content": item["content"]})
        mensagens.append({"role": "user", "content": pergunta})
        return mensagens

    def responder(
        self,
        pergunta: str,
        contexto_afd: str | None = None,
        historico: list[dict[str, str]] | None = None,
    ) -> RespostaLLM:
        """Gera uma resposta didática em português utilizando o Qwen3-0.6B (+ LoRA opcional)."""
        if not self.esta_carregado:
            status = self.verificar_disponibilidade()
            return RespostaLLM(
                sucesso=False,
                texto="",
                modelo_utilizado=self.config.base_model_id,
                adaptador_utilizado=self.config.adapter_path,
                erro=f"Modelo não carregado. {status.mensagem}",
            )

        import torch  # noqa: PLC0415

        mensagens = self._montar_mensagens(
            pergunta=pergunta,
            contexto_afd=contexto_afd,
            historico=historico,
        )

        try:
            prompt_formatado = self._tokenizer.apply_chat_template(
                mensagens,
                tokenize=False,
                add_generation_prompt=True,
                enable_thinking=self.config.enable_thinking,
            )
        except TypeError:
            prompt_formatado = self._tokenizer.apply_chat_template(
                mensagens,
                tokenize=False,
                add_generation_prompt=True,
            )

        inputs = self._tokenizer(prompt_formatado, return_tensors="pt")
        device_modelo = next(self._model.parameters()).device
        inputs = {k: v.to(device_modelo) for k, v in inputs.items()}

        kwargs_gen: dict[str, Any] = {
            "max_new_tokens": self.config.max_new_tokens,
            "do_sample": bool(self.config.do_sample and self.config.temperature > 0),
            "repetition_penalty": 1.15,
            "no_repeat_ngram_size": 4,
            "pad_token_id": self._tokenizer.pad_token_id or self._tokenizer.eos_token_id,
        }
        if kwargs_gen["do_sample"]:
            kwargs_gen["temperature"] = self.config.temperature

        with torch.no_grad():
            saida = self._model.generate(**inputs, **kwargs_gen)

        tokens_entrada = inputs["input_ids"].shape[1]
        tokens_gerados = saida[0][tokens_entrada:]
        texto = self._tokenizer.decode(tokens_gerados, skip_special_tokens=True).strip()

        return RespostaLLM(
            sucesso=True,
            texto=texto,
            modelo_utilizado=self.config.base_model_id,
            adaptador_utilizado=self.config.adapter_path,
        )
