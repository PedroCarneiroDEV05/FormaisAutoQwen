# FormaisAutoQwen V3 — Tutor de Autômatos Finitos Determinísticos (AFD)

Aplicação modular em Python para o projeto **FormaisAutoQwen V3**, combinando um **motor simbólico formal de AFDs** (independente de GPU/LLM) com uma **estrutura de integração opcional para `Qwen/Qwen3-0.6B` e adaptadores LoRA**.

> As versões anteriores (**V1** e **V2**) e os arquivos originais do backup são mantidos intactos fora desta pasta.

## Estrutura do Projeto

```text
FormaisAutoQwen_Implementacao/
├── main.py                         # Ponto de entrada principal (CLI, Web local ou execução em lote)
├── requirements.txt                # Dependências opcionais para LLM e pytest
├── README.md
├── configs/
│   └── default_config.json         # Configuração padrão do Qwen3-0.6B / LoRA
├── examples/
│   ├── afd_termina_em_1.json       # Exemplo de AFD válido e completo
│   └── afd_nao_deterministico.json # Exemplo com não determinismo e transição ausente
├── src/
│   ├── afd_models.py               # Modelos formais M = (Q, Σ, δ, q0, F) e resultados
│   ├── afd_parser.py               # Conversores de texto didático e JSON para AFD
│   ├── afd_engine.py               # Validador estrutural e simulador passo a passo
│   ├── qwen_client.py              # Carregamento opcional de Qwen3-0.6B + LoRA (PEFT)
│   ├── tutor.py                    # Orquestrador híbrido (motor simbólico + LLM opcional)
│   ├── cli.py                      # Interface interativa de linha de comando
│   └── web_ui.py                   # Interface Web local (http.server da biblioteca padrão)
└── tests/
    ├── test_afd_engine.py          # Testes unitários do motor simbólico
    ├── test_afd_parser.py          # Testes dos parsers de texto e JSON
    └── test_tutor_offline.py       # Testes do tutor funcionando sem LLM
```

## Funcionalidades Implementadas

### 1. Motor Simbólico de AFD (`src/afd_engine.py`, `src/afd_models.py`, `src/afd_parser.py`)
- Representação formal $M = (Q, \Sigma, \delta, q_0, F)$ com suporte a entradas em texto estruturado ou JSON.
- Validação de conjunto de estados $Q$, alfabeto $\Sigma$, estado inicial $q_0 \in Q$, estados finais $F \subseteq Q$ e referências de transições.
- Verificação rigorosa de **determinismo** (detecta múltiplos destinos para o mesmo par $(q, a)$ e rejeita transições $\varepsilon$).
- Verificação de **completude** em $Q \times \Sigma$, listando exatamente os pares ausentes, com opção de completar automaticamente via estado poço (`completar_com_estado_poco`).
- Detecção de erros estruturais e avisos didáticos (estados inalcançáveis a partir de $q_0$, $F = \emptyset$, transições redundantes).
- Simulação passo a passo de palavras (incluindo palavra vazia `""` / `ε`) com explicação didática em português.

### 2. Integração Opcional com Qwen3-0.6B e LoRA (`src/qwen_client.py`)
- Carregamento sob demanda de `Qwen/Qwen3-0.6B` via `transformers` e aplicação opcional de adaptador LoRA via `peft`.
- Verificação prévia de dependências (`torch`, `transformers`, `peft`), dispositivo (CPU/CUDA) e integridade do diretório do adaptador.
- Prompt de sistema didático em português ancorado no contexto formal validado pelo motor simbólico.
- **Modo Offline Garantido:** quando `torch`/`transformers` ou o modelo não estiverem disponíveis, a aplicação permanece operacional para validação, completamento e simulação simbólica.

## Como Executar

### 1. Modo Interativo (CLI) — sem necessidade de GPU/LLM
```bash
python main.py
```

### 2. Modo Interface Web Local (navegador)
```bash
python main.py --web --port 7860
```
Acesse `http://127.0.0.1:7860` para definir/validar AFDs, testar palavras e conversar com o tutor.

### 3. Validação e Simulação Direta via Linha de Comando
```bash
python main.py --arquivo examples/afd_termina_em_1.json --testar 1101 100 ε
```

### 4. Executando com Qwen3-0.6B (e adaptador LoRA opcional)
Após instalar as dependências opcionais (`pip install -r requirements.txt`):
```bash
python main.py --carregar-llm
# ou informando um adaptador LoRA treinado:
python main.py --carregar-llm --adapter caminho/para/adaptador
```

## Testes Automatizados

```bash
python -m unittest discover -s tests -v
```
(Também compatível com `pytest -v` caso o `pytest` esteja instalado.)
