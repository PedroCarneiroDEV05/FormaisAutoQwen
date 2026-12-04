# Preflight Empírico V4 — Fase 4.1

Este documento acompanha o notebook `notebooks/FormaisAutoQwen_V4_Treinamento.ipynb`, atualizado com uma etapa isolada `FASE 4.1 — PREFLIGHT EMPÍRICO`.

**Neste ambiente local nada foi executado:** não houve download de tokenizer ou modelo, treinamento, inferência, avaliação ou instalação de dependências.

## 1. O que a Fase 4.1 valida no Colab

A etapa é habilitada pela célula de controles:

- `EXECUTAR_PREFLIGHT_EMPIRICO = False` — liga apenas as verificações empíricas;
- `BAIXAR_TOKENIZER = False` — permite explicitamente `AutoTokenizer.from_pretrained("Qwen/Qwen3-0.6B")`;
- `EXECUTAR_TREINAMENTO = False` — permanece desabilitado;
- `MONTAR_DRIVE = False` — montagem do Drive também é explícita.

Verificações preparadas:

1. **Ambiente:** Python, PyTorch, CUDA, GPU, VRAM, BF16 e versões de `transformers`, `peft`, `datasets`, `accelerate`, `trl`.
2. **Tokenizer/chat template:** presença do template, EOS, PAD, vocab, formatação system/user/assistant e parâmetro `enable_thinking=False` com fallback `TypeError`.
3. **Masking empírico:** comparação entre o prefixo renderizado (`system+user`, `add_generation_prompt=True`) e o texto completo; quando compatível, `labels = -100` no prefixo e tokens válidos apenas no assistant; verificação do EOS no target.
4. **Comprimento:** percentis e máximo em tokens para train e validation, contagem acima de 1024/2048 e recomendação de `max_length`.
5. **APIs:** assinaturas reais de `SFTConfig`, `SFTTrainer`, `LoraConfig`, presença de `processing_class`/`tokenizer`, `assistant_only_loss`, parâmetros de precisão e checkpointing.
6. **Resultado consolidado:** dicionário `PREFLIGHT_RESULTADO` com os cinco critérios.

## 2. O que não é validado

- Não há download de pesos do modelo completo no preflight.
- Não há treinamento nem benchmark de treinamento.
- Não há inferência nem geração de respostas.
- Não há avaliação de modelo nem uso dos splits de teste.
- Não há instalação de dependências neste ambiente local; no Colab, a instalação ocorre na célula de dependências.
- Não há conexão com contas, uploads ou downloads locais.

## 3. Células que podem ser executadas no Colab

Podem ser executadas sem autorização adicional:

- ambiente (sem modelo);
- caminhos e proteção de splits (sem Drive, pois `MONTAR_DRIVE=False`);
- preparação estática com `executar_preflight`;
- controle da Fase 4.1 com switches desligados.

Dependem de ativação explícita na célula de controles:

- verificação de ambiente com `torch`;
- download e verificação do tokenizer (`BAIXAR_TOKENIZER=True`);
- masking empírico e medição de comprimento;
- verificação de APIs;
- montagem do Drive (`MONTAR_DRIVE=True`).

**Nunca executar** sem autorização futura: bloco de treinamento. Ele contém `EXECUTAR_TREINAMENTO=False` e, mesmo se ativado, levanta erro até que os datasets e APIs sejam validados.

## 4. Proteções

- `carregar_registros(..., permitidos=('train','validation'), strict=False)` é a única forma de carregar exemplos no notebook.
- O loader estrito do pipeline rejeita `test_structural` e `test_conceptual`.
- Nenhuma célula chama `permitidos=None` nem referencia arquivos de teste.
- Treinamento, Drive e tokenizer têm switches separados e desligados por padrão.
- Todas as células de código têm `execution_count = None` e `outputs = []`.

## 5. Resultados necessários para aprovar o treinamento

O treinamento só poderá ser autorizado quando, no Colab:

- `ambiente_ok = True` com GPU T4 detectada;
- `tokenizer_ok = True` com chat template presente;
- `masking_ok = True` com prefixo estável e labels somente no assistant;
- `comprimento_ok = True` com `max_length` suficiente e sem truncamento silencioso;
- `apis_ok = True` com assinaturas compatíveis;
- nenhum split de teste carregado.

Se o masking por prefixo falhar com o template real do Qwen3, a correção deve ser preparada sem modificar o dataset oficial. A avaliação final permanece planejada em `configs/avaliacao_v4_config.json` e só será executada após treinamento e seleção de modelo.

## 6. Compatibilidade T4 (planejada)

Modelo 0.6B em fp16, LoRA r=16, batch 1, acumulação 8, gradient checkpointing e sequências de até 2048 tokens são realistas para T4 16 GB com base na configuração V3 auditada. A Fase 4.1 confirma ambiente e limites reais; não executa treinamento nem benchmark.
