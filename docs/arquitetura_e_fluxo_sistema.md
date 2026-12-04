# Arquitetura e Fluxo Completo do Sistema — FormaisAutoQwen

Este documento descreve a arquitetura real implementada no repositório **FormaisAutoQwen**, com base exclusivamente nos módulos presentes em `main.py`, `src/`, `scripts/`, `configs/` e `notebooks/`.

---

## 1. Visão Geral do FormaisAutoQwen

O **FormaisAutoQwen** combina dois eixos complementares em Python ($\ge$ 3.10):

1. **Aplicação de Tutor Interativo (`main.py`, `src/tutor.py`, `src/afd_*.py`, `src/qwen_client.py`, `src/cli.py`, `src/web_ui.py`):**
   - Motor simbólico formal de Autômatos Finitos Determinísticos (AFDs) que funciona **100% offline**, sem GPU ou bibliotecas de ML.
   - Cliente opcional `TutorQwenLLM` para geração de respostas didáticas em português via `Qwen/Qwen3-0.6B` (+ adaptador LoRA opcional via `peft`), ancorado no contexto validado pelo motor simbólico.
2. **Pipeline Formal de Dados, Verificação e Treinamento V4 (`src/verificadores_v4/`, `src/geradores_v4/`, `scripts/preparar_treinamento_v4.py`, `notebooks/FormaisAutoQwen_V4_*.ipynb`):**
   - Verificadores formais independentes (`AFDCanonico`, simulador, transformações e equivalência), geradores determinísticos, auditoria e preparação de splits para fine-tuning no Google Colab.

---

## 2. Objetivo e Escopo Funcional da V4

- **Domínio atendido:** Autômatos Finitos Determinísticos $M = (Q, \Sigma, \delta, q_0, F)$ e fundamentos conceituais relacionados a AFDs e linguagens regulares.
- **Fora do escopo implementado:** o motor simbólico e os verificadores atuais **não** implementam execução ou conversão de AFNDs, expressões regulares, gramáticas livres de contexto ou autômatos com pilha (transições $\varepsilon$ são rejeitadas como erro estrutural de AFD).

---

## 3. Arquitetura Geral

```mermaid
flowchart TD
    User["Usuário (Terminal / Navegador)"] --> Main["main.py"]
    Main -->|"modo padrão"| CLI["src/cli.py (executar_cli)"]
    Main -->|"--web"| Web["src/web_ui.py (ThreadingHTTPServer)"]
    Main -->|"--arquivo / --testar"| Tutor["src/tutor.py (TutorAFD)"]
    CLI --> Tutor
    Web --> Tutor

    Tutor --> Parser["src/afd_parser.py"]
    Tutor --> Engine["src/afd_engine.py + src/afd_models.py"]
    Tutor --> Qwen["src/qwen_client.py (TutorQwenLLM - opcional)"]
    Qwen --> Base["Qwen/Qwen3-0.6B + LoRA (PEFT)"]

    subgraph PipelineV4["Pipeline Offline V4 (Dados, Verificação e Treino)"]
        Verif["src/verificadores_v4/"] --> Ger["src/geradores_v4/"]
        Ger --> Fase3["src/geradores_v4/fase3/"]
        Fase3 --> Fase4["src/geradores_v4/fase4/"]
        Prep["scripts/preparar_treinamento_v4.py"] --> Fase4
        Fase4 --> Splits["data/v4_fase4_preparado/ (train, validation)"]
        Splits --> NB["notebooks/FormaisAutoQwen_V4_Treinamento.ipynb"]
    end
```

> **Separação real de módulos:** não há acoplamento automático em tempo de execução entre `TutorAFD` e os pacotes `src/verificadores_v4/` ou `src/geradores_v4/`. Os pacotes V4 alimentam a geração, auditoria e preparação de datasets e validação estrutural do pipeline V4.

---

## 4. Componentes e Responsabilidades

| Módulo / Pacote | Responsabilidade real observada no código |
|---|---|
| `main.py` | Parse de argumentos CLI (`--config`, `--base-model`, `--adapter`, `--carregar-llm`, `--web`, `--host`, `--port`, `--arquivo`, `--testar`), leitura de `configs/default_config.json`, inicialização de `TutorAFD` e despacho para lote, Web UI ou CLI. |
| `src/afd_models.py` | Dataclasses `Transicao`, `EspecificacaoAFD`, `ProblemaEstrutural`, `ResultadoValidacao`, `PassoSimulacao` e `ResultadoSimulacao` (com `resumo_didatico()` e `explicacao_didatica()`). |
| `src/afd_parser.py` | `parse_afd_de_texto()`, `parse_afd_de_json()` e `carregar_afd_de_arquivo()`. |
| `src/afd_engine.py` | Classe `AFD`, `validar_especificacao_afd()`, `normalizar_palavra()` e completamento via `completar_com_estado_poco()`. |
| `src/tutor.py` | Classe `TutorAFD` e `RespostaTutor`: mantém estado do AFD carregado, executa validações/simulações simbólicas, constrói contexto formal (`gerar_contexto_simbolico()`) e roteia perguntas para `TutorQwenLLM` ou `_resposta_simbolica_offline()`. |
| `src/qwen_client.py` | `QwenConfig`, `StatusModelo`, `RespostaLLM`, `validar_diretorio_adaptador()` e `TutorQwenLLM` (`verificar_disponibilidade()`, `carregar()`, `responder()`). |
| `src/cli.py` | Loop interativo `executar_cli(tutor)` com comandos `/afd`, `/arquivo`, `/exemplo`, `/exemplo-erro`, `/validar`, `/completar`, `/testar`, `/status`, `/carregar-llm`, `/ajuda`, `/sair`. |
| `src/web_ui.py` | Servidor HTTP local `ThreadingHTTPServer` (`executar_web_ui`) com página HTML embutida e rotas JSON. |
| `src/verificadores_v4/` | Verificadores independentes da V4 (`AFDCanonico`, `validar_estrutura`, `simular_palavra`, `afds_equivalentes`, `validar_schema_json`, `verificar_t1`..`t4`). |
| `src/geradores_v4/` | Construtores determinísticos de AFDs, famílias, transformações controladas e subpacotes `fase3/` (catálogos, tarefas, auditoria) e `fase4/` (`config`, `data_pipeline`, `preflight`). |
| `scripts/preparar_treinamento_v4.py` | Executa `executar_preflight`, gera `data/v4_fase4_preparado/{train,validation}.jsonl`, relatórios e `hashes.txt` (rejeitando splits de teste). |

---

## 5. Funcionamento do Motor Simbólico de AFD (`src/afd_engine.py`)

O motor simbólico executa determinística e matematicamente:
- **Validação estrutural (`validar_especificacao_afd`):** verifica $Q \neq \emptyset$, $\Sigma \neq \emptyset$, $q_0 \in Q$, $F \subseteq Q$, referências válidas em $\delta$, ausência de transições $\varepsilon$, determinismo (no máximo 1 destino por $(q, a)$), completude em $Q \times \Sigma$ e estados inalcançáveis a partir de $q_0$.
- **Completamento (`completar_com_estado_poco`):** quando o AFD é determinístico mas parcial, cria um estado-poço não final com auto-laços para todos os símbolos de $\Sigma$ e redireciona transições ausentes.
- **Simulação (`AFD.simular`):** normaliza notações de palavra vazia (`""`, `ε`, `eps`, `epsilon`, `λ`), valida se cada símbolo pertence a $\Sigma$ e registra cada `PassoSimulacao` até verificar se o estado final pertence a $F$.

---

## 6. Papel dos Geradores e Verificadores V4

- **`src/verificadores_v4/` (Fase 1 V4):** pacote independente sem dependência de LLM ou geradores; valida documentos contra schemas (`configs/afd-v4-1.schema.json`, `configs/v4-fase3-*.schema.json`), representa AFDs canônicos (`AFDCanonico`), verifica equivalência entre AFDs (`afds_equivalentes`) e valida transformações (`verificar_t1` a `verificar_t4`).
- **`src/geradores_v4/` (Fases 2, 3 e 4 V4):** constrói instâncias parametrizadas por família, gera tarefas e realizações no formato `messages`, executa auditorias (`auditoria.py`) e prepara os splits isolados `train` e `validation` na Fase 4 (`data_pipeline.py`, `preflight.py`).

---

## 7. Integração com `Qwen/Qwen3-0.6B` e Adaptador LoRA

Em `src/qwen_client.py`:
- **Diagnóstico prévio (`verificar_disponibilidade`):** verifica a presença de `torch`, `transformers`, `peft`, `accelerate` e `safetensors`, detecta CUDA e valida `adapter_config.json` + `adapter_model.safetensors` (ou `.bin`) quando `adapter_path` é informado.
- **Carregamento (`carregar`):** carrega `AutoTokenizer` e `AutoModelForCausalLM.from_pretrained(base_model_id)` e, se houver `adapter_path`, acopla o adaptador via `PeftModel.from_pretrained`.
- **Geração (`responder`):** monta `messages` (`system` + histórico recente + `user` com contexto simbólico opcional), aplica `tokenizer.apply_chat_template(..., enable_thinking=self.config.enable_thinking)` e executa `model.generate` (`temperature=0.0`, `do_sample=False`, `max_new_tokens=768` por padrão em `configs/default_config.json`).

---

## 8. Fluxo de Entrada do Usuário até a Resposta

```mermaid
sequenceDiagram
    participant U as Usuário (CLI/Web)
    participant T as TutorAFD (src/tutor.py)
    participant S as Motor Simbólico (src/afd_engine.py)
    participant Q as TutorQwenLLM (src/qwen_client.py)

    U->>T: Envia definição de AFD ou palavra
    T->>S: validar_especificacao_afd / simular_palavra
    S-->>T: ResultadoValidacao / ResultadoSimulacao (exato)
    T-->>U: Resumo ou explicação simbólica

    U->>T: Envia pergunta em linguagem natural (perguntar)
    alt Qwen3-0.6B carregado (esta_carregado == True)
        T->>T: gerar_contexto_simbolico()
        T->>Q: responder(pergunta, contexto_afd, historico)
        Q-->>T: RespostaLLM (sucesso / texto)
        T-->>U: RespostaTutor(origem="qwen")
    else LLM não carregado ou erro na geração
        T->>T: _resposta_simbolica_offline(pergunta)
        T-->>U: RespostaTutor(origem="simbolico")
    end
```

---

## 9. Separação entre Validação Simbólica e Geração Neural

```mermaid
flowchart LR
    subgraph Simbolico["Núcleo Simbólico Determinístico"]
        E1["src/afd_engine.py"]
        E2["src/verificadores_v4/"]
    end

    subgraph Neural["Camada Neural Opcional"]
        L1["src/qwen_client.py (Qwen3-0.6B + LoRA)"]
    end

    E1 -->|"Contexto validado (somente leitura)"| L1
    E1 -->|"Veredito exato de validação/simulação"| Out["Resposta ao Usuário"]
    L1 -->|"Explicação em linguagem natural"| Out
```

- **O modelo neural não executa validações formais:** toda verificação de determinismo, completude, erros estruturais e aceitação de palavras no tutor em execução é feita exclusivamente pelo código Python determinístico de `src/afd_engine.py`.
- O papel do `TutorQwenLLM` é exclusivamente gerar explicações em linguagem natural, recebendo o diagnóstico simbólico como contexto de entrada quando houver um AFD carregado.

---

## 10. Interfaces Disponíveis e seus Fluxos

1. **CLI Interativa (`src/cli.py`):** executada por `python main.py`; aceita comandos com `/` para carregar, validar, completar ou simular AFDs, ou texto livre para consultar o tutor.
2. **Modo Lote via CLI (`main.py`):** `python main.py --arquivo <caminho> [--testar p1 p2 ...]` valida o AFD, simula as palavras indicadas e encerra retornando código `0` (válido) ou `1` (inválido).
3. **Interface Web Local (`src/web_ui.py`):** iniciada com `python main.py --web [--host 127.0.0.1] [--port 7860]`. Rotas reais implementadas:
   - `GET /`: página HTML interativa.
   - `GET /api/status`: status de carregamento do modelo/GPU/adaptador.
   - `POST /api/validar`: recebe `{"texto": ...}` e retorna diagnóstico estrutural.
   - `POST /api/completar`: completa o AFD atual com estado-poço.
   - `POST /api/simular`: recebe `{"palavra": ...}` e retorna o rastreamento passo a passo.
   - `POST /api/chat`: recebe `{"pergunta": ...}` e retorna `RespostaTutor`.

---

## 11. Dependências e Ambiente de Execução

- **Modo simbólico offline, CLI, Web UI e testes (`unittest`):** utilizam apenas a **biblioteca padrão do Python ($\ge$ 3.10)**.
- **Dependências opcionais para inferência LLM local (`requirements.txt`):** `torch>=2.6.0`, `transformers>=4.51.0,<6.0.0`, `peft>=0.15.0`, `accelerate>=1.0.0`, `safetensors>=0.4.0` (e `pytest>=8.0.0` opcional).
- **Dependências de treinamento no Google Colab (`requirements_colab.txt`):** acrescenta `trl>=0.16.0`, `datasets>=3.0.0`, `huggingface_hub>=0.29.0` para execução em GPU Tesla T4.

---

## 12. Organização dos Diretórios

- `main.py`, `requirements.txt`, `requirements_colab.txt`, `README.md`
- `src/`: aplicação (`afd_*.py`, `tutor.py`, `qwen_client.py`, `cli.py`, `web_ui.py`), geradores V3/V4 (`geradores_v4/`) e verificadores V4 (`verificadores_v4/`)
- `tests/`: 11 suítes de testes automatizados (V3 e V4)
- `configs/`: configurações de modelo/treino/avaliação e schemas JSON
- `data/`: datasets V3 (`v3/`, `v3_corrigida/`) e V4 (`v4_fase3/`, `v4_fase3_corrigida/`, `v4_fase4_preparado/`)
- `docs/`: decisões, especificações, auditorias, preflight e relatórios técnicos
- `notebooks/`: `FormaisAutoQwen_V4_Treinamento.ipynb`, `FormaisAutoQwen_V4_Avaliacao_Final.ipynb` e `FormaisAutoQwen_V3_Treinamento.ipynb`
- `scripts/`: `generate_dataset_v3.py`, `generate_dataset_v3_corrigida.py`, `preparar_treinamento_v4.py`
- `examples/` e `resultados/v3/`

---

## 13. Limitações Arquiteturais

- Escopo restrito a AFDs no motor simbólico (sem suporte nativo no `afd_engine.py` para AFND, ER, AP ou GLC).
- Os verificadores V4 (`src/verificadores_v4/`) não estão integrados em tempo real ao `TutorAFD` para pós-validar respostas abertas geradas pelo LLM.
- Sem GPU/dependências de ML instaladas localmente, o chat em linguagem natural opera apenas em fallback simbólico determinístico.
- Os pesos do adaptador V4 residem no Google Drive, não estando embutidos no repositório.

---

## 14. Instruções de Execução e Reprodução Comprovadas

- **CLI offline:** `python main.py`
- **Web UI local:** `python main.py --web --port 7860`
- **Validação/simulação em lote:** `python main.py --arquivo examples/afd_termina_em_1.json --testar 1101 100 ε`
- **Com Qwen3-0.6B e adaptador LoRA local:** `python main.py --carregar-llm --adapter <caminho_adaptador>`
- **Suíte de testes automatizados:** `python -m unittest discover -s tests -v`
- **Reprodução da preparação de splits V4:** `python scripts/preparar_treinamento_v4.py --saida <dir_vazio>`
- **Treinamento/avaliação V4 (Colab GPU T4):** executar `notebooks/FormaisAutoQwen_V4_Treinamento.ipynb` e, separadamente, `notebooks/FormaisAutoQwen_V4_Avaliacao_Final.ipynb`.
