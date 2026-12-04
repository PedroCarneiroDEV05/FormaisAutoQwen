# Evolução Técnica e Metodológica do FormaisAutoQwen (V1 a V4)

Este documento registra a trajetória técnica e metodológica do projeto **FormaisAutoQwen**, com base exclusivamente nas evidências preservadas no repositório atual (`docs/`, `data/`, `resultados/`, `src/`, `notebooks/`, `README.md` e histórico Git) e no arquivo local `FormaisAutoQwen_Arquivo_Local/`.

> **Nota sobre lacunas históricas:** os artefatos originais das versões **V1** e **V2** não integram o repositório Git atual nem a pasta `FormaisAutoQwen_Arquivo_Local/`. Sempre que uma informação sobre V1 ou V2 não puder ser comprovada diretamente nos arquivos preservados, ela é explicitamente marcada como **Não documentado**.

---

## 1. Apresentação e Objetivo do Projeto

O **FormaisAutoQwen** é um projeto acadêmico voltado ao desenvolvimento de um tutor de **Linguagens Formais e Autômatos** em português, baseado no *Small Language Model* **`Qwen/Qwen3-0.6B`** adaptado com **LoRA**, combinado (a partir da V3) a um **motor simbólico determinístico em Python** para Autômatos Finitos Determinísticos (AFDs).

---

## 2. Contexto e Motivação

Modelos de linguagem de pequeno porte (`0,6B` parâmetros) apresentam limitações conhecidas para manter consistência formal em definições $M = (Q, \Sigma, \delta, q_0, F)$, verificar determinismo/completude e simular cadeias passo a passo sem alucinações. A motivação central ao longo das iterações foi:
1. Especializar o modelo com dados estruturados e pedagogicamente consistentes em português;
2. Garantir rigor matemático por meio de verificação simbólica independente da geração neural;
3. Estabelecer rastreabilidade, isolamento estrito dos conjuntos de teste e reprodutibilidade experimental.

---

## 3. Evolução Cronológica das Versões (V1, V2, V3 e V4)

- **V1:** *Não documentado nos arquivos preservados do repositório atual* (não há código, datasets, logs ou relatórios da V1 no repositório Git nem em `FormaisAutoQwen_Arquivo_Local/`).
- **V2:** *Não documentado nos arquivos preservados do repositório atual* (apenas referenciada historicamente de forma indireta; seus datasets, adaptadores e relatórios originais não constam nos arquivos locais atuais).
- **V3 (Implementação modular + Dataset V3 / V3 Corrigida):**
  - Criação da aplicação modular com motor simbólico (`src/afd_engine.py`, `src/afd_models.py`, `src/afd_parser.py`), orquestrador `TutorAFD` (`src/tutor.py`), cliente opcional `TutorQwenLLM` (`src/qwen_client.py`), CLI (`src/cli.py`), Web UI local (`src/web_ui.py`) e suíte de testes.
  - Geração inicial do dataset em `data/v3/` (766 exemplos), seguida de correção estrutural em `data/v3_corrigida/` (243 exemplos), eliminando vazamento de nomes e agrupando por `familia_canonica`.
  - Treinamento executado no Google Colab em `2026-11-29` (`resultados/v3/run_metadata.json`, commit `88d8a62`), atingindo `best_eval_loss = 0,224331` e gerando 26 registros de avaliação em `resultados/v3/avaliacao_formal_v3.jsonl`.
- **V4 (Pipeline Formal Verificável + Reorganização do Repositório):**
  - Introdução dos pacotes independentes `src/verificadores_v4/` (Fase 1) e `src/geradores_v4/` (Fases 2, 3 e 4), schemas JSON (`configs/afd-v4-1.schema.json`, `configs/v4-fase3-*.schema.json`), auditoria independente da Fase 3 (`AUD-001` a `AUD-007`), dataset corrigido `data/v4_fase3_corrigida/messages.jsonl` (1.036 exemplos) e splits preparados em `data/v4_fase4_preparado/`.
  - Preflight empírico (`docs/preflight_empirico_v4.md`), treinamento em GPU Tesla T4 (`best_eval_loss = 0,267040` na Época 2 / step 96) e avaliação final separada (`test_structural`: 56,25%; `test_conceptual`: 8,89%), registrados em `docs/relatorio_treinamento_avaliacao_v4.md`.
  - Reorganização do projeto para a raiz do repositório GitHub no commit `0c34a05`.

---

## 4. Mudanças de Escopo e Decisões Metodológicas

- **Da V3 para a V4:**
  - Formalização por contrato JSON (`afd-v4-1`) com verificação independente de schema, canonicidade, simulação, buscas S1–S3, equivalência exata e transformações T1–T4 (`docs/decisoes_v4_fase1.md`).
  - Restrição explícita de operações: a operação booleana `F12` permaneceu reservada/não implementada (`docs/especificacao_v4_fase3.md`).
  - Na correção da Fase 3 (`docs/decisoes_v4_fase3_corrigida.md`), todos os prompts que dependem de AFD passaram a ser **autossuficientes** (incluindo o documento AFD completo no `user`, resolvendo `AUD-001`), e portadores de erro passaram a usar mutação isolada com declaração de erros secundários.
  - Na Fase 4 (`docs/estrategia_treinamento_v4.md`), passou-se a exigir **mascaramento somente sobre tokens de `assistant`** (`-100` em `system` e `user`), `enable_thinking=False` fixo e rejeição explícita de splits de teste no loader de treino.

---

## 5. Evolução da Geração e Preparação dos Dados

| Etapa / Dataset | Quantidade | Splits | Principais características |
|---|---:|---|---|
| **V1 / V2** | *Não documentado* | *Não documentado* | Artefatos originais ausentes do repositório atual. |
| **V3 (`data/v3/`)** | 766 | `train`: 581 / `val`: 92 / `test`: 93 | Primeira geração automatizada com motor simbólico (`scripts/generate_dataset_v3.py`). |
| **V3 Corrigida (`data/v3_corrigida/`)** | 243 | `train`: 191 / `val`: 26 / `test`: 26 | Remoção de vazamento de nomes no prompt, agrupamento por `familia_canonica` (zero sobreposição entre splits) e ampliação de `fundamentos` (`41` exemplos, `16,9%`). |
| **V4 Fase 3 (`data/v4_fase3/`)** | 1.036 | `train`: 384 / `validation`: 184 / `test_structural`: 288 / `test_conceptual`: 180 | Dataset gerado antes da correção de suficiência de prompts (`AUD-001`). |
| **V4 Fase 3 Corrigida (`data/v4_fase3_corrigida/`)** | 1.036 | Mesma divisão (`384 / 184 / 288 / 180`) | Prompts autossuficientes com AFDs completos, formato `messages.jsonl` e hashes SHA-256 registrados. |
| **V4 Fase 4 Preparado (`data/v4_fase4_preparado/`)** | 568 | `train`: 384 / `validation`: 184 | Splits finais de treino/validação extraídos por `scripts/preparar_treinamento_v4.py`, com isolamento físico de `test_structural` e `test_conceptual`. |

---

## 6. Evolução da Arquitetura e dos Componentes

- **V1 e V2:** *Não documentado* no código atual.
- **V3:** estruturou a aplicação interativa (`main.py`, `src/afd_models.py`, `src/afd_parser.py`, `src/afd_engine.py`, `src/tutor.py`, `src/qwen_client.py`, `src/cli.py`, `src/web_ui.py`), permitindo operação simbólica offline completa e integração opcional com `Qwen/Qwen3-0.6B` + LoRA.
- **V4:** adicionou os pacotes modulares `src/verificadores_v4/` e `src/geradores_v4/` (com subpacotes `fase3/` e `fase4/`) voltados à verificação formal independente, construção parametrizada, auditoria e preflight de treinamento, mantendo a aplicação interativa intacta e a separação entre validação simbólica e geração neural (`docs/arquitetura_e_fluxo_sistema.md`).

---

## 7. Evolução do Treinamento e Avaliação

- **V1 e V2:** *Não documentado* nos arquivos atuais.
- **V3 (`resultados/v3/run_metadata.json`):**
  - Treino em `Qwen/Qwen3-0.6B`, LoRA (`r=16`, `alpha=32`, `dropout=0.05`), 5 épocas, `lr=5e-5`, `cosine`, `warmup_steps=12`, batch efetivo `8`, `fp16=True`, `max_length=1024`, `enable_thinking=False`.
  - Melhor `eval_loss`: **`0,224331`** (`checkpoint-120`).
  - Avaliação registrada em `resultados/v3/avaliacao_formal_v3.jsonl` (26 casos de teste), sem métrica agregada numérica salva no repositório.
- **V4 (`docs/relatorio_treinamento_avaliacao_v4.md`):**
  - Treino em `Qwen/Qwen3-0.6B`, LoRA (`r=16`, `alpha=32`, `dropout=0.05`, `10.092.544` parâmetros = `1,6650%`), 3 épocas (144 steps), `lr=1e-4`, `cosine`, `warmup_steps=15`, batch efetivo `8`, `fp16=True`, `max_length=2048`, mascaramento somente em `assistant`.
  - Melhor `eval_loss`: **`0,267040`** (Época 2 / step 96; subiu para `0,283581` na Época 3, restaurando `checkpoint-96`).
  - Avaliação final separada em `notebooks/FormaisAutoQwen_V4_Avaliacao_Final.ipynb`: **`test_structural` = 56,25% (162/288)** e **`test_conceptual` = 8,89% (16/180)** por *Exact Match*.

---

## 8. Justificativa Técnica para o Escopo Adotado na V4

A V4 priorizou **AFDs** e **fundamentos conceituais relacionados** pelos seguintes motivos técnicos documentados:
1. **Verificabilidade exata:** propriedades de AFDs (determinismo, completude, simulação, equivalência via produto cartesiano, transformações T1–T4) admitem verificação matemática determinística completa em `src/verificadores_v4/`.
2. **Qualidade antes da amplitude:** a auditoria da V4 Fase 3 (`docs/auditoria_independente_v4_fase3.md`) mostrou que mesmo restringindo o domínio a AFDs havia falhas críticas de suficiência de prompt (`AUD-001`) que precisavam ser resolvidas antes de expandir para AFNDs, expressões regulares, gramáticas ou autômatos com pilha.
3. **Capacidade do modelo de `0,6B`:** concentrar o conjunto de treino em um domínio formal bem delimitado reduz ambiguidade e permite medir objetivamente acertos estruturais versus respostas conceituais abertas.

---

## 9. Comparação entre Versões

| Versão | Objetivo | Escopo funcional | Abordagem técnica | Dados disponíveis | Treinamento e avaliação comprovados | Principais avanços | Limitações conhecidas |
|---|---|---|---|---|---|---|---|
| **V1** | *Não documentado* | *Não documentado* | *Não documentado* | *Não documentado* | *Não documentado* | *Não documentado* | Artefatos originais ausentes do repositório atual. |
| **V2** | *Não documentado* | *Não documentado* | *Não documentado* | *Não documentado* | *Não documentado* | *Não documentado* | Artefatos originais ausentes do repositório atual. |
| **V3** | Tutor de AFDs com motor simbólico + LoRA | Validação, completamento, simulação de AFDs, CLI, Web UI e LLM opcional | `src/afd_engine.py` + `TutorAFD` + `TutorQwenLLM` (`Qwen3-0.6B` + LoRA) | `data/v3/` (766) e `data/v3_corrigida/` (243: 191/26/26) | `best_eval_loss = 0,224331` (5 épocas, `max_length=1024`); 26 respostas em `avaliacao_formal_v3.jsonl` | Motor simbólico offline, eliminação de vazamento por `familia_canonica`, interfaces CLI/Web | Sem mascaramento somente-`assistant` dedicado no pipeline V3; sem métrica agregada salva para os 26 casos de teste. |
| **V4** | Tutor e pipeline formal auditável de AFDs e fundamentos | AFDs (`afd-v4-1`), S1–S3, equivalência, T1–T4, portadores de erro, compostos (sem F12) e CC1–CC6 | `src/verificadores_v4/` + `src/geradores_v4/` + preflight + LoRA (`r=16`) | `data/v4_fase3_corrigida/` (1.036) e `data/v4_fase4_preparado/` (384/184) | `best_eval_loss = 0,267040` (Época 2 / step 96); `test_structural`: 56,25% (162/288); `test_conceptual`: 8,89% (16/180) | Schemas formais, auditorias independentes, prompts autossuficientes, masking somente-`assistant`, splits de teste estrutural vs. conceitual isolados | *Exact Match* baixo em respostas conceituais abertas (8,89%); `src/verificadores_v4/` não integrado em tempo real ao `TutorAFD`; pesos no Drive. |

---

## 10. Resultados Efetivamente Comprovados

- **Motor simbólico e pipeline (`tests/`):** 174 testes automatizados aprovados localmente (`python -m unittest discover -s tests -v`).
- **V3 (`resultados/v3/run_metadata.json`):** `best_eval_loss = 0,2243313193321228` em `26` exemplos de validação (`checkpoint-120`).
- **V4 (`docs/relatorio_treinamento_avaliacao_v4.md`):**
  - Validação (`184` exemplos): `eval_loss` de `0,342524` (Época 1) → **`0,267040`** (Época 2 / step 96) → `0,283581` (Época 3).
  - Avaliação final: **`test_structural` = 56,25% (162/288)** e **`test_conceptual` = 8,89% (16/180)** por *Exact Match*.

---

## 11. Análise Crítica e Limitações Identificadas

1. **Melhoria de processo e dados vs. desempenho absoluto:** os maiores avanços da V3 para a V4 estão no rigor de engenharia e metodologia — verificação formal independente, auditoria contra vazamento, prompts autossuficientes (`AUD-001`), mascaramento exclusivo de `assistant` e separação de testes estruturais e conceituais.
2. **Impossibilidade de comparação numérica direta V3 vs. V4:** não se pode afirmar superioridade quantitativa de desempenho entre V3 e V4, pois os datasets, o tamanho das amostras (`26` vs. `288 + 180`), a formulação dos prompts e as métricas disponíveis são distintos (e a V4 não possui `test_structural`/`test_conceptual` avaliados na V3, nem há baseline sem LoRA registrado localmente na V4).
3. **Limitação do *Exact Match*:** o *Exact Match* de `8,89%` em `test_conceptual` (contra `56,25%` em `test_structural`) reflete principalmente a rigidez da comparação literal em texto dissertativo livre de um modelo `0,6B`, não medindo isoladamente a validade pedagógica parcial de respostas com redação alternativa.
4. **Separação entre validação simbólica e explicação neural:** no estado atual, o rigor matemático da aplicação em execução depende do motor simbólico determinístico (`src/afd_engine.py`), enquanto o modelo neural atua opcionalmente na camada explicativa.

---

## 12. Lições Aprendidas e Próximas Possibilidades de Evolução

### Lições aprendidas
- Pequenos ajustes em formato de prompt (como omissão do AFD no enunciado em `AUD-001`) comprometem totalmente a aprendibilidade da tarefa, independentemente do modelo.
- Auditorias estáticas e preflight empírico antes do treino evitam desperdício de GPU com truncamento silencioso ou falhas de mascaramento.
- Separar testes estruturais de conceituais expõe claramente onde o modelo pequeno acerta padrões formais versus onde sofre com generalização discursiva.

### Próximas possibilidades de evolução
- Incorporar avaliação por **rubrica semântica e verificadores simbólicos** sobre as respostas geradas (além de *Exact Match*), comparando diretamente com o modelo-base sem adaptador.
- Integrar os verificadores formais de `src/verificadores_v4/` em tempo real ao fluxo de pós-validação do `TutorAFD`.
- Testar modelos-base de maior capacidade (mantendo a mesma arquitetura híbrida) e, somente após consolidação de AFDs, expandir o domínio para AFNDs, expressões regulares e gramáticas formais.
