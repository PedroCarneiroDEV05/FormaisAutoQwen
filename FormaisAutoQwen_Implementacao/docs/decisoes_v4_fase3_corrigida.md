# Decisões da Correção V4 Fase 3 — AUD-001 a AUD-007

Este documento descreve a versão corrigida em `data/v4_fase3_corrigida/`. A versão auditada `data/v4_fase3/` e o relatório `docs/auditoria_independente_v4_fase3.md` foram preservados como registro histórico.

## 1. Decisões por achado

### AUD-001 — prompts autossuficientes

- **Interpretação, S1, S2, S3 e validação:** o prompt agora contém o documento AFD completo (`afd-v4-1`), a regra de aceitacao, a palavra ou o requisito de validação e a pergunta especifica.
- **Construção:** o prompt traz apenas a definicao semantica, alfabeto, restricoes, objetivo e formato esperado. O AFD-resposta nao e revelado; a resposta continua verificavel pelo construtor da familia.
- **Equivalência:** o prompt contém os dois documentos AFD, a definicao de equivalencia e solicita veredito, justificativa e contraexemplo quando aplicavel. O veredito nao aparece no prompt.
- **Compostos:** todos os 48 prompts incluem as definicoes das duas instancias de origem (family, justificativa, restricoes, alfabeto e parametros), a operacao semantica e a pergunta. Nao ha AFD composto e nao ha operacao booleana F12.
- **Erros:** o documento mutado permanece integralmente no prompt; a resposta declara erro primario, evidencia, consequencia, erros secundarios e correcao.
- **Fundamentos e CC1–CC6:** permaneceram conceituais. Nenhum AFD foi adicionado ao prompt conceitual e FND22 nao foi reintroduzido.

### AUD-002 — adapter de treinamento

Implementado em `src/geradores_v4/fase3/adapter.py`, com contrato em `configs/v4-fase3-messages.schema.json`.

- Conversao deterministica `record -> messages`.
- Mensagens: `system`, `user` (exatamente o prompt), `assistant` (exatamente a resposta de referencia).
- Sidecar mantém `source_task_id`, split, categoria, rubrica, familia, `source_ids` e proveniencia.
- Nenhum campo interno de auditoria entra no conteúdo das mensagens.
- Nenhuma resposta aparece no user.
- Nenhum exemplo cruza splits: cada registro gera exatamente um exemplo com o mesmo split.
- CLI: `python -B -m src.geradores_v4.fase3.adapter --entrada <dataset.jsonl> --saida <messages.jsonl>`.

### AUD-003 — auxiliares de erro

Os 24 portadores de erro de `test_conceptual` passaram a referenciar os auxiliares por `realization_id` (`ERR_AUX::<instance>::V0`), que existe em `catalogo_realizacoes.json → aux_erro`. Nenhum auxiliar foi misturado às 96 realizações regulares ou às 16 EQ, e nenhum auxiliar aparece em tarefa conceitual sem justificativa: ele aparece apenas como documento-base de erro.

### AUD-004 — erros secundários

Estratégia de mutação isolada:

- `ESTADOS_VAZIO`: documenta `kind = invalid_structure`, sem Q/Q0/F/delta associados.
- `ALFABETO_VAZIO`: Sigma vazio com delta e contagem zerados.
- `TRANSICAO_ORIGEM_INVALIDA` e `SIMBOLO_FORA_DO_ALFABETO`: a transicao original é preservada e uma copia invalida é adicionada, evitando transicao ausente.
- `NAO_DETERMINISMO`: usa um destino alternativo real do proprio Q, com pool filtrado para AFDs com pelo menos dois estados.
- `TRANSICAO_AUSENTE`: contagem declarada ajustada ao tamanho real do delta.
- Gerador falha se qualquer documento mutado tiver erro estrutural secundario; na versao corrigida: 0/168.

Quando nao ha secundarios, a resposta e a rubrica dizem explicitamente `erros secundarios: nenhum`.

### AUD-005 — diversidade

- Templates de interpretacao, construcao, simulacao e validacao ampliados de 4 para 8 variantes deterministicas por `task_id` (SHA-256 mod 8), deterministicas e sem aleatoriedade.
- Respostas CC1–CC6 agora incluem a rubrica da categoria e parametros sem chaves, eliminando respostas identicas entre categorias para a mesma instancia.
- Metricas com a normalizacao deste documento (IDs, documentos JSON e palavras entre aspas substituidos por marcadores):
  - prompts normalizados unicos: 160 (original) → 629 (corrigida);
  - respostas normalizadas unicas: 80 → 232;
  - respostas exatas unicas: 316 → 462;
  - duplicatas exatas de prompt: 0 → 0.

### AUD-006 — schema independente

`jsonschema` continua indisponivel e nao foi instalado. A versao corrigida passou pelo validador independente do auditor e pelo validador do projeto; a limitacao permanece registrada.

### AUD-007 — reprodutibilidade

A geracao foi executada duas vezes em diretorios distintos com `hashes.txt` identico. Hash do dataset corrigido: `948411ea07ecd50126bbc0cde07411613d26454c8c542fc32945bc9c71731449`. Hash das mensagens: `24a6e70c1785c27705071fc8c6c35121721b73a4be66f5091e9e57c7089de7db`.

## 2. Contratos e artefatos

Dataset corrigido em `data/v4_fase3_corrigida/`:

- `dataset.jsonl`
- `messages.jsonl`
- `catalogo_instancias.json`
- `catalogo_realizacoes.json`
- `relatorio_quantitativos.json`
- `relatorio_validacao.json`
- `relatorio_conversao.json`
- `hashes.txt`
- `manifest.json` (`schema_version = v4-fase3-manifest-2`)

Quantitativos e splits permaneceram: 1036 tarefas; 576/8/144/92/168/48; train 384, validation 184, test_structural 288, test_conceptual 180; principal 988; geral 1036; `k = 0`.

## 3. Reproducao

```powershell
python -B -m unittest discover -s tests -p "test_*.py" -v
python -B -m src.geradores_v4.fase3.dataset --saida <diretorio_novo>
python -B -m src.geradores_v4.fase3.adapter --entrada <diretorio_novo>\dataset.jsonl --saida <diretorio_novo>\messages.jsonl
```

## 4. Limitacoes

- Nenhum treinamento ou inferencia foi executado.
- A compatibilidade final com o tokenizer/modelo-alvo ainda depende de decisao futura; o adapter entrega formato ChatML/message-based, nao um tokenizer especifico.
- Validacao externa com `jsonschema` permanece pendente.
- Os 8 AFDs auxiliares continuam fora de 96/112 e existem apenas como base para portadores de erro.
