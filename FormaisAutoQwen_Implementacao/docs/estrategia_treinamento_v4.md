# Estratégia de Preparação para Treinamento — FormaisAutoQwen V4 Fase 4

Este documento descreve a preparação estática do fine-tuning futuro. **Nenhum treinamento, inferência, download de modelo ou instalação de dependências foi executado.**

## 1. Auditoria da infraestrutura existente

### 1.1 Reutilizável

| Recurso | Estado | Uso na V4 |
|---|---|---|
| `configs/training_v3_config.json` | Auditado, compatível com T4 | Referência para LoRA r=16/alpha=32, fp16, batch 1, acumulação 8, semente 42 |
| `requirements_colab.txt` | Presente | Base para instalação futura autorizada; versões mínimas documentadas |
| `FormaisAutoQwen_V3_Treinamento.ipynb` | Presente, 27 células | Inspiração para GPU check, Drive, retomada de checkpoint e registro de versões |
| `TREINAMENTO_COLAB_V3.md` | Presente | Guia operacional de Colab/T4/Drive |
| `src/qwen_client.py` | Presente | Confirma padrão de chat template com `enable_thinking=False` e pad=eos |
| `configs/afd-v4-1.schema.json` | Inalterado | Base formal para validação das respostas |
| `src/verificadores_v4/` | Funcional | Usado na auditoria e preflight estático |

### 1.2 Precisa de correção / substituição

- Caminhos de dados V3 (`data/v3_corrigida/train.jsonl`, `val.jsonl`, `test.jsonl`) **não** podem ser reutilizados.
- Notebook V3 usa `SFTTrainer` com dataset de texto; a V4 exige mascaramento somente-assistant e prompt com AFD completo.
- `enable_thinking` precisa ser fixado em `False` tanto no treino quanto na futura inferência.
- `max_length` precisa ser medido com o tokenizer real; a V4 não pode presumir 1024 sem medição.

### 1.3 Obsoleto para a V4

- Configuração V3 de dataset e nomes de diretórios de resultados `FormaisAutoQwen_V3`.
- Referências a 191/26 exemplos do V3.
- Qualquer uso de `test.jsonl` como fonte de decisão.

### 1.4 Ainda inexistente

- Configuração V4 versionada (criada nesta missão).
- Pipeline que carrega somente train/validation e rejeita splits de teste (criado).
- Plano de mascaramento de labels (criado).
- Notebook V4 com guarda de execução (criado).
- Protocolo de avaliação V4 (criado).
- Compatibilidade empírica com tokenizer/transformers/peft/trl (pendente; bibliotecas não instaladas neste ambiente).

## 2. Modelo-alvo: Qwen3-0.6B

Identificação planejada: `Qwen/Qwen3-0.6B`, com `trust_remote_code=False`.

Compatibilidade **documentada/planejada**, não comprovada neste ambiente:

- `AutoModelForCausalLM` + `AutoTokenizer` (conforme V3 e `qwen_client.py`).
- Chat template via `apply_chat_template`, com `enable_thinking=False`.
- Formato `system/user/assistant` compatível com o template Qwen3; deve ser verificado no momento autorizado.
- Tokens especiais: template Qwen3 usa tokens de chat; o token de fim de turno deve ser usado como EOS da resposta. Não afirmar o token literal sem inspecionar o tokenizer.
- Se `pad_token` for ausente, usar `eos_token` como pad e mascarar padding com `-100`.
- Treinar somente sobre tokens assistant: sistem e user mascarados; EOS do assistant incluído no target.
- LoRA é compatível em princípio com os módulos de atenção e MLP do Qwen3; a lista exata deve ser confirmada com `get_peft_model` em etapa autorizada.
- QLoRA é viável em T4, mas **não recomendado** para 0.6B: o modelo em fp16 cabe e quantização adicionaria risco sem benefício necessário.

Riscos de versão: `transformers`, `peft`, `trl`, `datasets` e `accelerate` evoluem rapidamente; `SFTConfig`, `SFTTrainer` e `assistant_only_loss` podem mudar de assinatura. O notebook usa detecção de assinatura e guardas para reduzir esse risco; a validação real depende das versões instaladas no Colab.

## 3. Configuração recomendada

| Parâmetro | Valor | Justificativa |
|---|---|---|
| Épocas | 3 | 384 exemplos; menos que as 5 da V3 para reduzir overfitting com prompts mais ricos |
| LR | 1e-4 | Conservador para LoRA r=16 com 0.6B |
| Scheduler | cosine + warmup 0.1 | Estabiliza início e convergência curta |
| Weight decay | 0.01 | Regularização leve |
| Batch efetivo | 8 (1 × 8 acumulação) | Cabe em T4 16 GB com checkpointing |
| `r` / `alpha` / dropout | 16 / 32 / 0.05 | Configuração V3 já auditada |
| Target modules | q/k/v/o + gate/up/down | Cobertura padrão de atenção e MLP |
| Precisão | fp16, bf16=false | T4 não tem bf16 nativo confiável |
| Gradient checkpointing | true | Reduz memória |
| Packing | false | Preserva limites de mensagem e mascaramento |
| `max_length` | 2048 com medição automática | Prompts V4 contêm AFD completo; medir antes de fixar |
| Seed | 42 | Reproduz configuração anterior |
| Early stopping | false | Validação pequena; usar `load_best_model_at_end` por `eval_loss` |
| Checkpoints | por época, reter 2 | Equilíbrio between recuperação e espaço no Drive |
| Retomada | `auto` | Retoma último `checkpoint-*` no Drive |

Alternativas: se `eval_loss` oscilar, reduzir LR para 5e-5; se faltar memória, reduzir `max_length` após medição ou usar QLoRA apenas com justificativa registrada.

## 4. Processamento de mensagens e mascaramento

Fonte: `data/v4_fase3_corrigida/messages.jsonl` — 1036 registros já convertidos pelo adapter.

Pipeline:

1. Carregar somente `split ∈ {train, validation}`; qualquer split de teste causa falha.
2. Ordenar por `task_id`.
3. Para cada registro:
   - `messages` Mantidos integralmente;
   - `target_text` = conteúdo `assistant`;
   - `prompt_text` = concatenação determinística de `system` + `user` para inspeção estática;
   - `labels_plan`: `train_on_roles=["assistant"]`, `mask_roles=["system","user"]`, `mask_value=-100`, EOS appendado após assistant, padding mascarado.
4. No momento autorizado, aplicar `apply_chat_template` com `enable_thinking=False`, tokenizar e mascarar todos os tokens anteriores ao assistant com `-100`.

O prompt de sistema é genérico e não contém respostas. A resposta não aparece no user (verificado por teste).

## 5. Separação de dados e proteção dos testes

| Split | Uso |
|---|---|
| train (384) | Único conjunto usado para gradientes |
| validation (184) | Único conjunto usado para `eval_loss` e seleção de checkpoint |
| test_structural (288) | Isolado; não carregado no pipeline |
| test_conceptual (180) | Isolado; não carregado no pipeline |

Os splits de teste não são usados para hiperparâmetros, early stopping, escolha de checkpoint nem decisões iterativas. A avaliação final será executada em etapa separada, após a seleção do modelo, conforme `configs/avaliacao_v4_config.json`.

## 6. Colab / T4 / Google Drive

- GPU: Tesla T4 16 GB.
- Instalação futura: `requirements_colab.txt`, somente em etapa autorizada.
- Drive: `/content/drive/MyDrive/FormaisAutoQwen_V4/resultados/`.
- Checkpoints: `resultados/checkpoints/`; adapter final: `resultados/adaptador_final/`; logs: `resultados/logs/`.
- Retomada: `RESUME_FROM_CHECKPOINT="auto"` procura o maior `checkpoint-*`.
- Dados de train/validation lidos do repositório clonado; resultados gravados no Drive para evitar perda em quedas de sessão.
- Nenhuma conta foi conectada e nenhum upload/download foi realizado nesta missão.

## 7. Avaliação planejada

Comparar baseline e modelo ajustado com os mesmos casos, template, parâmetros de geração (`temperature=0`, `max_new_tokens=512`, `enable_thinking=false`) e rubricas. Métricas por categoria: correção de simulação, construção, equivalência, diagnóstico de erro, fundamentos, conceituais CC e compostos. Métricas transversais: alucinação, insuficiência de informação, validade sintática, coerência da justificativa. Nenhuma avaliação foi executada.

## 8. Reprodução

```powershell
python -B -m unittest tests.test_fase4 -v
python -B scripts\preparar_treinamento_v4.py --saida data\v4_fase4_preparado
```

O script falha se o hash do dataset aprovado divergir ou se qualquer split de teste entrar no pipeline.

## 9. Limitações

- `torch`, `transformers`, `peft`, `trl`, `datasets`, `accelerate` e `jsonschema` não estão instalados neste ambiente.
- Comprimento real em tokens não foi medido; preflight usa limites de caracteres e configura medição futura.
- Compatibilidade com o chat template Qwen3 é planejada, não comprovada empiricamente.
- Nenhum treinamento, inferência ou download foi executado.
