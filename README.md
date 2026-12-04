# FormaisAutoQwen

**Tutor inteligente de Linguagens Formais e Autômatos baseado em `Qwen/Qwen3-0.6B` (LoRA) integrado a um motor simbólico formal de Autômatos Finitos Determinísticos (AFDs) em Python.**

---

## 1. Sobre o Projeto e Objetivo Educacional

O **FormaisAutoQwen** é um projeto acadêmico voltado ao desenvolvimento de um *Small Language Model* (SLM) especializado no ensino universitário de **Linguagens Formais e Autômatos**, com foco em **Autômatos Finitos Determinísticos (AFDs)**.

Seu objetivo educacional é atuar como tutor didático em português capaz de:
- Explicar fundamentos formais da quíntupla $M = (Q, \Sigma, \delta, q_0, F)$ e propriedades de linguagens regulares.
- Construir, interpretar e validar definições formais de AFDs.
- Simular palavras passo a passo (incluindo a palavra vazia $\varepsilon$).
- Diagnosticar erros estruturais (não-determinismo, incompletude, estados inválidos, ausência de estados finais) e orientar a correção.
- Reconhecer limitações quando não houver informação suficiente, evitando inventar transições ou estados.

---

## 2. Visão Geral da Arquitetura

O projeto adota uma **arquitetura híbrida** que separa a verificação matemática exata da geração explicativa em linguagem natural:

1. **Motor Simbólico Formal (`src/afd_engine.py`, `src/afd_models.py`, `src/afd_parser.py` e `src/verificadores_v4/`):**
   - Executa validação estrutural, verificação de determinismo/completude, completamento com estado-poço, simulação passo a passo e checagem de equivalência sem depender de GPU ou LLM.
   - Garante funcionamento **100% offline** mesmo quando `torch`/`transformers` não estão instalados.
2. **Camada de LLM e Orquestração (`src/qwen_client.py`, `src/tutor.py`):**
   - Carrega opcionalmente o modelo-base `Qwen/Qwen3-0.6B` com adaptador LoRA via `peft`.
   - Ancora as respostas do modelo no diagnóstico validado pelo motor simbólico.
3. **Interfaces de Uso (`main.py`, `src/cli.py`, `src/web_ui.py`):**
   - Linha de comando interativa (CLI), execução direta por arquivo (`--arquivo` / `--testar`) e interface Web local via `http.server` da biblioteca padrão.
4. **Pipeline de Dados e Auditoria V4 (`src/geradores_v4/`, `scripts/preparar_treinamento_v4.py`):**
   - Geração determinística, verificação simbólica, conversão para formato `messages`, preflight empírico e separação estrita entre treino, validação e splits de teste.

---

## 3. Organização dos Diretórios

```text
FormaisAutoQwen/
├── main.py                              # Ponto de entrada (CLI, Web local, execução direta)
├── requirements.txt                     # Dependências locais opcionais (LLM e pytest)
├── requirements_colab.txt               # Dependências para treinamento no Google Colab
├── README.md                            # Documentação principal do projeto
├── .gitignore                           # Proteção contra pesos, checkpoints, caches e backups
├── configs/                             # Configurações e schemas JSON (V3 e V4)
│   ├── afd-v4-1.schema.json
│   ├── avaliacao_v4_config.json
│   ├── default_config.json
│   ├── lora_v4_config.json
│   ├── training_v3_config.json
│   ├── training_v4_config.json
│   ├── v4-fase3-dataset.schema.json
│   └── v4-fase3-messages.schema.json
├── data/                                # Datasets e manifestos auditados
│   ├── v3/                              # Histórico V3 original
│   ├── v3_corrigida/                    # Histórico V3 corrigido
│   ├── v4_fase3/                        # Histórico pré-correção V4 Fase 3
│   ├── v4_fase3_corrigida/              # Dataset V4 completo (com splits de teste isolados)
│   └── v4_fase4_preparado/              # Splits train/validation preparados para treino V4
├── docs/                                # Decisões, especificações, auditorias e guias
├── examples/                            # Exemplos JSON de AFDs válidos e inválidos
├── notebooks/
│   ├── FormaisAutoQwen_V4_Treinamento.ipynb   # Notebook principal V4 (preflight, treino e avaliação)
│   └── FormaisAutoQwen_V3_Treinamento.ipynb   # Notebook legado V3
├── resultados/
│   └── v3/                              # Métricas e gráficos leves históricos da V3
├── scripts/
│   ├── generate_dataset_v3.py
│   ├── generate_dataset_v3_corrigida.py
│   └── preparar_treinamento_v4.py
├── src/                                 # Código-fonte (motor AFD, tutor, geradores e verificadores V4)
└── tests/                               # Suíte de testes automatizados (V3 e V4)
```

---

## 4. Tecnologias e Dependências

| Tecnologia | Finalidade |
|---|---|
| Python ($\ge$ 3.10) | Motor simbólico, pipeline de dados, CLI, Web UI e testes |
| `Qwen/Qwen3-0.6B` | Modelo-base de linguagem |
| `transformers` | Carregamento de modelo, tokenizer e `apply_chat_template` |
| `peft` (LoRA) | Ajuste fino eficiente em parâmetros |
| `trl` (`SFTTrainer` / `SFTConfig`) | Treinamento supervisionado (SFT) |
| `datasets` / `accelerate` / `safetensors` | Manipulação de splits, treino em GPU e serialização |
| Google Colab (GPU Tesla T4) | Ambiente de execução do treinamento e avaliação da V4 |

---

## 5. Datasets e Processo de Preparação (V4)

O dataset oficial da V4 encontra-se em `data/v4_fase3_corrigida/messages.jsonl` e os splits preparados para treino estão em `data/v4_fase4_preparado/` (gerados por `scripts/preparar_treinamento_v4.py` com verificação de hashes SHA-256 e preflight estático):

- **`train.jsonl`:** **384 exemplos** (`regular_com_afd`: 240, `portador_erro`: 96, `fundamento`: 48).
- **`validation.jsonl`:** **184 exemplos** (`regular_com_afd`: 144, `portador_erro`: 24, `fundamento`: 16).
- **Isolamento estrito dos testes:** os splits `test_structural` e `test_conceptual` pertencem exclusivamente à etapa final de avaliação (`configs/avaliacao_v4_config.json`) e são rejeitados pelo pipeline de preparação de treino.

---

## 6. Configurações de Treinamento e LoRA (V4)

Definidas em `configs/training_v4_config.json` e `configs/lora_v4_config.json`:

- **Modelo-base:** `Qwen/Qwen3-0.6B` (`trust_remote_code=false`, `fp16=true`, `bf16=false`, `gradient_checkpointing=true`)
- **Template e mascaramento:** `apply_chat_template(..., enable_thinking=false)`, `max_length=2048` (estratégia `measure_then_cap`), treinamento somente sobre tokens de `assistant` (roles `system` e `user` mascarados com `-100`), `packing=false`.
- **LoRA:** `r=16`, `lora_alpha=32`, `lora_dropout=0.05`, `bias="none"`, `task_type="CAUSAL_LM"`, `target_modules=["q_proj", "k_proj", "v_proj", "o_proj", "gate_proj", "up_proj", "down_proj"]`.
- **Otimização:** `num_train_epochs=3`, `per_device_train_batch_size=1`, `gradient_accumulation_steps=8` (batch efetivo = 8), `learning_rate=1e-4`, `lr_scheduler_type="cosine"`, `warmup_ratio=0.1`, `weight_decay=0.01`, `eval_strategy="epoch"`, `save_strategy="epoch"`, `load_best_model_at_end=true` (`metric_for_best_model="eval_loss"`), `seed=42`.

---

## 7. Protocolo de Avaliação e Resultados Efetivamente Obtidos (V4)

O protocolo de avaliação (`configs/avaliacao_v4_config.json`) compara o modelo ajustado em condições determinísticas (`temperature=0.0`, `top_p=1.0`, `max_new_tokens=512`, `enable_thinking=false`) sobre os dois conjuntos mantidos isolados durante todo o treinamento.

Resultados registrados na avaliação final da V4:
- **`test_structural`:** Exact Match de **56,25%** (**162 / 288**).
- **`test_conceptual`:** Exact Match de **8,89%** (**16 / 180**).

> **Nota metodológica:** *Exact Match* é uma métrica estrita (exige correspondência literal exata) e, isoladamente, não representa toda a qualidade pedagógica, a coerência das explicações passo a passo ou eventuais variações válidas de formulação em linguagem natural.

> **Aviso sobre pesos e checkpoints:** os pesos dos adaptadores LoRA, checkpoints intermediários e artefatos completos de execução do treinamento e avaliação da V4 permanecem armazenados no **Google Drive** e **não** são distribuídos por este repositório GitHub.

---

## 8. Como Executar Localmente

### Modo Interativo (CLI — sem necessidade de GPU/LLM)
```bash
python main.py
```

### Interface Web Local
```bash
python main.py --web --port 7860
```
Acesse `http://127.0.0.1:7860` no navegador para definir/validar AFDs, testar palavras e interagir com o tutor.

### Validação e Simulação Direta via Linha de Comando
```bash
python main.py --arquivo examples/afd_termina_em_1.json --testar 1101 100 ε
```

### Execução com `Qwen/Qwen3-0.6B` e Adaptador LoRA Local (Opcional)
Após instalar as dependências opcionais (`pip install -r requirements.txt`):
```bash
python main.py --carregar-llm
# Ou apontando para o diretório do adaptador salvo localmente a partir do Google Drive:
python main.py --carregar-llm --adapter caminho/para/adaptador_final
```

---

## 9. Como Executar os Testes

```bash
python -m unittest discover -s tests -v
```
*(Compatível também com `pytest -v` quando instalado.)*

---

## 10. Reprodução do Treinamento no Google Colab

1. Abra `notebooks/FormaisAutoQwen_V4_Treinamento.ipynb` no Google Colab com acelerador **GPU Tesla T4**.
2. Clone o repositório e execute as células de verificação de ambiente e preflight empírico.
3. Monte o Google Drive para gravação de checkpoints, logs e do adaptador LoRA final em `/content/drive/MyDrive/FormaisAutoQwen_V4/resultados`.
4. Consulte também a documentação técnica complementar em `docs/` (incluindo `docs/estrategia_treinamento_v4.md`, `docs/preflight_empirico_v4.md` e `docs/TREINAMENTO_COLAB_V3.md`).

---

## 11. Evolução Técnica (V3 → V4) e Limitações Conhecidas

### Evolução V3 → V4
- **V3:** introdução do motor simbólico de AFDs, correção de vazamento de nomes e isomorfismo (`data/v3_corrigida/`), e primeiro pipeline reproduzível em Colab com `max_length=1024`.
- **V4:** adição dos pacotes modulares `src/geradores_v4/` e `src/verificadores_v4/`, schemas formais (`configs/*.schema.json`), ampliação para 384 exemplos de treino e 184 de validação com prompts contendo AFDs completos, mascaramento explícito somente sobre tokens de `assistant`, `max_length=2048`, preflight empírico documentado em `docs/` e separação entre `test_structural` e `test_conceptual`.

### Limitações Conhecidas
- O modelo base `Qwen/Qwen3-0.6B` possui capacidade reduzida para raciocínio conceitual aberto e generalização semântica estrita, refletida especialmente no *Exact Match* de `test_conceptual` (8,89%).
- A avaliação automática por *Exact Match* penaliza respostas semanticamente válidas cuja redação difere da referência esperada.
- Os pesos e checkpoints completos da V4 não acompanham o repositório GitHub (ficam no Google Drive), exigindo acesso externo ou novo treinamento no Colab para uso do adaptador LoRA V4.

---

## 12. Documentação Técnica

- [Arquitetura e Fluxo do Sistema](docs/arquitetura_e_fluxo_sistema.md) — Visão geral, componentes, diagramas e separação simbólico/neural.
- [Relatório de Treinamento e Avaliação V4](docs/relatorio_treinamento_avaliacao_v4.md) — Configurações executadas, métricas de validação, integridade do adaptador e resultados em teste.
- [Evolução Histórica V1–V4](docs/evolucao_projeto_v1_v4.md) — Linha do tempo técnica, comparações e lições aprendidas.
- [Estratégia de Treinamento V4](docs/estrategia_treinamento_v4.md) — Diretrizes de preparação, mascaramento e hiperparâmetros da V4.
- [Preflight Empírico V4](docs/preflight_empirico_v4.md) — Verificações e pré-condições experimentais antes do treinamento.
- [Auditoria da Preparação V4](docs/auditoria_preparacao_v4_fase4.md) — Auditoria do pipeline de preparação da Fase 4.
- [Decisões Técnicas da V4 — Fase 1](docs/decisoes_v4_fase1.md) — Contratos formais e decisões iniciais da V4.
- [Decisões da Fase 3](docs/decisoes_v4_fase3.md) — Contratos e definições de geração de dados da Fase 3.
- [Decisões após Correções da Fase 3](docs/decisoes_v4_fase3_corrigida.md) — Ajustes aplicados após auditoria da Fase 3.
