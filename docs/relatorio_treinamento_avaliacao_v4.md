# Relatório Técnico de Treinamento e Avaliação — FormaisAutoQwen V4

Este documento registra oficialmente os parâmetros executados, as evidências empíricas e os resultados obtidos no treinamento e na avaliação final do **FormaisAutoQwen V4**.

> **Rastreabilidade das fontes consultadas:**
> - **Outputs de execução preservados:** `FormaisAutoQwen_Arquivo_Local/FormaisAutoQwen_V4_Treinamento_EXECUTADO_BACKUP.ipynb` (Células 3, 4, 30, 34, 36, 44, 45, 46, 52 e 53) e `notebooks/FormaisAutoQwen_V4_Avaliacao_Final.ipynb`.
> - **Configurações e documentos locais:** `configs/training_v4_config.json`, `configs/lora_v4_config.json`, `configs/avaliacao_v4_config.json`, `docs/estrategia_treinamento_v4.md`, `docs/preflight_empirico_v4.md`, `docs/auditoria_preparacao_v4_fase4.md` e `data/v4_fase3_corrigida/messages.jsonl`.
> - **Artefatos externos (Google Drive):** `/content/drive/MyDrive/FormaisAutoQwen_V4/resultados/` (pesos, checkpoints, `training_logs.json` e `resultados_avaliacao_final.json` — não versionados no GitHub).

---

## 1. Objetivo do Experimento

Avaliar a especialização do modelo de linguagem pequeno **`Qwen/Qwen3-0.6B`** por meio de *fine-tuning* supervisionado com **LoRA** sobre o dataset auditado da V4 (`data/v4_fase3_corrigida/messages.jsonl`), visando atuar como tutor didático de **Autômatos Finitos Determinísticos (AFDs)** e conceitos relacionados de Linguagens Formais e Autômatos em português, mantendo separação estrita entre treino, validação e conjuntos finais de teste.

---

## 2. Modelo-Base e Método de Fine-Tuning

- **Modelo-base:** `Qwen/Qwen3-0.6B` (`606.142.464` parâmetros totais; 311 tensores carregados; `trust_remote_code=False`).
- **Método de adaptação:** **LoRA** (*Low-Rank Adaptation*, via `peft`).
- **Parâmetros treináveis (output Célula 44):** **`10.092.544`** parâmetros treináveis (**`1,6650%`** do total).
- **Configuração LoRA (`configs/lora_v4_config.json` e confirmada na auditoria pós-treino Célula 46):**
  - `r = 16`, `lora_alpha = 32`, `lora_dropout = 0.05`, `bias = "none"`, `task_type = "CAUSAL_LM"`.
  - Módulos alvo: `q_proj`, `k_proj`, `v_proj`, `o_proj`, `gate_proj`, `up_proj`, `down_proj`.

---

## 3. Dataset e Divisão dos Dados

Fonte oficial: `data/v4_fase3_corrigida/messages.jsonl` (**1.036** exemplos totais no formato `messages`), com splits preparados em `data/v4_fase4_preparado/` e **isolamento estrito** dos conjuntos de teste:

| Split | Quantidade | Finalidade | Fonte confirmada |
|---|---:|---|---|
| `train` | **384** | Ajuste dos pesos LoRA | `data/v4_fase4_preparado/train.jsonl` / Célula 44 |
| `validation` | **184** | Avaliação por época e seleção de checkpoint (`eval_loss`) | `data/v4_fase4_preparado/validation.jsonl` / Célula 44 |
| `test_structural` | **288** | Avaliação final (isolado durante todo o treino) | `data/v4_fase3_corrigida/messages.jsonl` / Célula 52 |
| `test_conceptual` | **180** | Avaliação final (isolado durante todo o treino) | `data/v4_fase3_corrigida/messages.jsonl` / Célula 52 |
| **Total** | **1.036** | — | — |

---

## 4. Ambiente Computacional Utilizado

| Componente | Especificação confirmada | Fonte |
|---|---|---|
| Plataforma | Google Colab | `training_v4_config.json` / Notebook V4 |
| GPU | **Tesla T4** (`14,56 GB` VRAM, Compute Capability `(7, 5)`) | Outputs Células 4 e 30 |
| Python | `3.13.18` | Output Célula 3 |
| PyTorch / CUDA | `2.6.0+cu124` (preflight Célula 3/30) → `2.14.1+cu130` (runtime Célula 4) | Outputs Células 3, 4 e 30 |
| Transformers | `4.51.0` (Célula 3) / `5.24.0` (runtime efetivo no treino, Célula 43) | Outputs Células 3 e 43 |
| PEFT / Datasets / Accelerate | `peft 0.14.0`, `datasets 3.2.0`, `accelerate 1.3.0` (registrados na Célula 3) | Output Célula 3 |

---

## 5. Configuração Efetivamente Executada

Extraída da Célula 44 do notebook executado em confronto com `configs/training_v4_config.json`:

| Parâmetro | Valor configurado / executado | Observação |
|---|---|---|
| `num_train_epochs` | `3` | 48 steps por época (144 steps totais) |
| `per_device_train_batch_size` | `1` | Compatível com T4 16 GB |
| `gradient_accumulation_steps` | `8` | Batch efetivo = `8` |
| `learning_rate` | `1e-4` (`0.0001`) | — |
| `lr_scheduler_type` | `cosine` | — |
| `warmup` | `warmup_steps = 15` | Fallback automático de `warmup_ratio = 0.1` (output Célula 44) |
| `weight_decay` | `0.01` | — |
| `fp16` / `bf16` | `fp16 = True` / `bf16 = False` | T4 sem `bf16` nativo |
| `eval_strategy` / `save_strategy` | `epoch` / `epoch` | — |
| `load_best_model_at_end` | `True` (`metric_for_best_model = "eval_loss"`) | — |
| `max_length` | `2048` | Validado no preflight (Célula 36: `min=156`, `p50=422`, `p99=665`, `max=716`, `0` exemplos `>1024`) |
| Mascaramento de labels | Somente tokens `assistant` (`-100` em `system`/`user`) | Validado na Célula 34 e aplicado via `collate_fn` |
| `seed` | `42` | — |

---

## 6. Procedimento de Treinamento

1. **Preflight empírico (Células 30–36):** confirmou GPU Tesla T4, estabilidade do `chat_template` de `Qwen/Qwen3-0.6B` com `enable_thinking=False`, mascaramento correto (`system`, `user` e cabeçalho do `assistant` em `-100`; tokens da resposta e `EOS` final supervisionados) e comprimento máximo real de `716` tokens (`0` truncamentos em `max_length=2048`).
2. **Treinamento (Célula 44):** carregou exclusivamente `train.jsonl` (384) e `validation.jsonl` (184), aplicou LoRA (`r=16`, `alpha=32`), executou 3 épocas (144 steps) com avaliação ao fim de cada época e salvou o melhor modelo ao final em `/content/drive/MyDrive/FormaisAutoQwen_V4/resultados/adaptador_final`.

---

## 7. Resultados de Treinamento e Validação

### 7.1 Evolução de `eval_loss` por época (Output Célula 45 — `training_logs.json`)

| Época | Step | `eval_loss` | Observação |
|---:|---:|---:|---|
| `1.0` | `48` | `0.3425235450267792` | Primeira avaliação |
| `2.0` | `96` | **`0.26704010367393494`** | **Melhor `eval_loss` registrada** |
| `3.0` | `144` | `0.2835807800292969` | Leve subida de `eval_loss` na 3ª época |
| Final (`load_best_model_at_end`) | `144` | `0.26704010367393494` | Confirma restauração do melhor checkpoint (`checkpoint-96`) |

> **Dados pendentes:** os valores passo a passo de **`train_loss`** (loss de treinamento) não foram impressos nos outputs do notebook; permanecem apenas no arquivo `training_logs.json` salvo no Google Drive.

---

## 8. Seleção do Checkpoint e Integridade do Adaptador

A auditoria pós-treinamento (Células 45 e 46) confirmou:
- Checkpoints persistidos no Drive: `checkpoint-96` (Época 2) e `checkpoint-144` (Época 3).
- **`adaptador_final/adapter_model.safetensors`** (`40.422.168` bytes) possui SHA-256 **`0ce684381f76af6fe4d6a50265c6ffae76903f100f6d9dc86d4c35d0cd4dbdc1`**.
- **`checkpoint-96/adapter_model.safetensors`** possui o **mesmo SHA-256** (`0ce684381f76af6fe4d6a50265c6ffae76903f100f6d9dc86d4c35d0cd4dbdc1`).
- Comparação direta via `safe_open`: **392 chaves de tensores idênticas**, com equivalência matemática confirmada entre o adaptador final e `checkpoint-96`.

---

## 9. Metodologia da Avaliação Final

Definida em `configs/avaliacao_v4_config.json` e executada nas Células 52–53 (atualmente isoladas em `notebooks/FormaisAutoQwen_V4_Avaliacao_Final.ipynb`):
- Carregamento exclusivo dos splits `test_structural` (288) e `test_conceptual` (180) a partir de `data/v4_fase3_corrigida/messages.jsonl`.
- Aplicação do mesmo `chat_template` (`enable_thinking=False`, `add_generation_prompt=True`).
- Decodificação determinística (`do_sample=False`), comparando a resposta gerada (`skip_special_tokens=True`, `.strip().lower()`) com o gabarito via **Exact Match** (correspondência exata).

---

## 10. Resultados de `test_structural`

- **Total avaliado:** `288` exemplos (tempo registrado no output: `24 min 11 s`, ~`5,04 s/exemplo`).
- **Acurácia de Correspondência Exata (*Exact Match*):** **`0,5625` (`56,25%`)** → **`162 / 288`** acertos exatos.

---

## 11. Resultados de `test_conceptual`

- **Total avaliado:** `180` exemplos (tempo registrado no output: `20 min 30 s`, ~`6,83 s/exemplo`).
- **Acurácia de Correspondência Exata (*Exact Match*):** **`0,0889` (`8,89%`)** → **`16 / 180`** acertos exatos.

### Resumo consolidado da avaliação final (Outputs Células 52–53)

| Conjunto de Teste | Exemplos | Tempo de execução | Acertos Exatos | *Exact Match* | Fonte |
|---|---:|---|---:|---:|---|
| `test_structural` | 288 | 24 min 11 s | **162 / 288** | **56,25%** | Output Célula 53 |
| `test_conceptual` | 180 | 20 min 30 s | **16 / 180** | **8,89%** | Output Célula 53 |

> **Dados pendentes:** o detalhamento por categoria (`regular_com_afd`, `portador_erro`, `fundamento`, `conceitual_sem_afd`, `composta`, `EQ`) e eventual execução comparativa do modelo-base sem LoRA constam apenas em `resultados_avaliacao_final.json` no Google Drive (se executada), não estando disponíveis localmente neste repositório.

---

## 12. Análise e Interpretação dos Resultados

1. **Loss de validação vs. comportamento em teste:** a `eval_loss` mede a verossimilhança token a token no conjunto de validação (`0,26704` na Época 2, subindo para `0,28358` na Época 3 — sinalizando início de *overfitting* e justificando o uso do `checkpoint-96`), mas uma loss baixa não garante acerto literal completo em sequências longas ou abertas.
2. **Discrepância entre `test_structural` (56,25%) e `test_conceptual` (8,89%):** deve ser interpretada com cautela. Tarefas estruturais possuem formato e saída mais padronizados (estados, símbolos, vereditos), favorecendo correspondência literal, enquanto questões conceituais admitem múltiplas formulações corretas em português.
3. **Limitação da métrica *Exact Match*:** *Exact Match* exige igualdade literal completa (após `.strip().lower()`). Uma resposta pedagogicamente clara, correta e bem justificada que utilize sinônimos, ordem diferente de frases ou formatação distinta é contabilizada como erro nessa métrica.
4. **Integridade metodológica:** os splits `test_structural` e `test_conceptual` permaneceram reservados exclusivamente para esta avaliação final, não tendo sido usados para seleção de hiperparâmetros ou escolha do checkpoint (`checkpoint-96` foi selecionado via `eval_loss` em `validation`).
5. **Escopo das conclusões:** os resultados não devem ser apresentados como prova de domínio geral de Linguagens Formais e Autômatos; não há aqui comparação quantitativa direta contra a V3 ou contra o modelo-base sem adaptador, pois os conjuntos de teste e protocolos diferem (e não há registro local da execução do baseline V4).

---

## 13. Limitações Experimentais

- Capacidade intrínseca limitada de um modelo de `0,6B` parâmetros para raciocínio conceitual aberto e síntese explicativa longa.
- Avaliação automatizada restrita a *Exact Match* nos outputs disponíveis localmente (sem avaliação qualitativa humana ou por rubrica semântica anexada ao repositório).
- Ausência local dos arquivos `training_logs.json` (curva completa de `train_loss`) e `resultados_avaliacao_final.json` (respostas individuais e métricas por categoria), mantidos no Google Drive.

---

## 14. Reprodutibilidade e Localização dos Artefatos

### Artefatos no repositório GitHub (`commit 0c34a05`)
- **Notebook de treino (travado com `EXECUTAR_TREINAMENTO = False`):** `notebooks/FormaisAutoQwen_V4_Treinamento.ipynb`
- **Notebook de avaliação final:** `notebooks/FormaisAutoQwen_V4_Avaliacao_Final.ipynb`
- **Configurações:** `configs/training_v4_config.json`, `configs/lora_v4_config.json`, `configs/avaliacao_v4_config.json`
- **Datasets oficiais (`LF` e SHA-256 validados):**
  - `data/v4_fase3_corrigida/messages.jsonl` (`24a6e70c1785c27705071fc8c6c35121721b73a4be66f5091e9e57c7089de7db`)
  - `data/v4_fase3_corrigida/manifest.json` (`4a387ec45ab2f2576507d1cebafac4bace6dc22ef15713e420c0a067cf42d7c2`)
  - `data/v4_fase4_preparado/train.jsonl` e `validation.jsonl`

### Artefatos externos (Google Drive — `/content/drive/MyDrive/FormaisAutoQwen_V4/resultados/`)
Confirmados nos outputs das Células 45, 46 e 53:

| Artefato | Tamanho (bytes) | SHA-256 confirmado |
|---|---:|---|
| `adaptador_final/adapter_model.safetensors` | 40.422.168 | `0ce684381f76af6fe4d6a50265c6ffae76903f100f6d9dc86d4c35d0cd4dbdc1` |
| `adaptador_final/adapter_config.json` | 1.195 | `b89061fafe3da828243884a9b7ea75b8857e969cce806830550d6ea5c751046d` |
| `adaptador_final/tokenizer.json` | 11.422.650 | `be75606093db2094d7cd20f3c2f385c212750648bd6ea4fb2bf507a6a4c55506` |
| `adaptador_final/tokenizer_config.json` | 694 | `04b1682c59acbd057f4c9072297faa73d56fc9de053094c659cdb4c464f58f86` |
| `adaptador_final/chat_template.jinja` | 4.168 | `a55ee1b1660128b7098723e0abcd92caa0788061051c62d51cbe87d9cf1974d8` |
| `adaptador_final/training_logs.json` | 3.276 | `2a3ff369217b34c3523e5cdaf6a92fba3d3f497abc8a9a1d5b714f23e5ecd2c9` |
| `adaptador_final/README.md` | 5.184 | `8abfdf61ec73f9c55bb3a2287b1963e07ffb3fbf9974200506e16ceb6dcd0622` |
| `checkpoints/checkpoint-96/` e `checkpoint-144/` | — | `checkpoint-96` idêntico ao adaptador final |
| `avaliacao_final/resultados_avaliacao_final.json` | — | Exportado na Célula 53 (Google Drive) |

---

## 15. Conclusão

O experimento V4 cumpriu todas as etapas planejadas de preflight, treinamento supervisionado com mascaramento exclusivo em `assistant`, seleção de checkpoint via `eval_loss` em validação (`0,267040` na Época 2 / step 96) e avaliação final sobre splits reservados (`test_structural`: 56,25%; `test_conceptual`: 8,89%). O registro técnico permanece aberto apenas para eventual anexação dos logs completos do Google Drive (`training_logs.json` e detalhamento por categoria de `resultados_avaliacao_final.json`), caso você opte por trazê-los na etapa acadêmica.
