# Auditoria Independente Pós-Implementação — FormaisAutoQwen V4 Fase 3

**Veredito: C — NÃO APROVADO para preparação do treinamento.**

## 1. Escopo

Auditados: `data/v4_fase3/dataset.jsonl`, catálogos, relatórios, `hashes.txt`, `manifest.json`, `configs/v4-fase3-dataset.schema.json`, `configs/afd-v4-1.schema.json`, `docs/decisoes_v4_fase3.md`, código da Fase 3, verificadores da Fase 1, geradores da Fase 2 e testes relevantes.

Modo somente leitura: nenhum artefato foi alterado ou regenerado. O único arquivo criado é este relatório. `data/v3_corrigida/test.jsonl` e artefatos protegidos da V3 não foram acessados. Clone `FormaisAutoQwen_Auditoria` não foi utilizado.

## 2. Método

- Scripts temporários fora do projeto, em memória/saída textual, para:
  - validação independente do contrato (sem usar o validador do projeto);
  - contagens diretas do JSONL;
  - verificação de hashes reais;
  - recomputação de equivalência e de diagnósticos;
  - análise de similaridade lexical/n-gramas e de reutilização de instâncias;
  - métricas de diversidade.
- Testes executados: Fases 1, 2 e testes clássicos — 115 testes, OK.
- Não foi executado `tests/test_fase3.py` nesta auditoria porque ele regenera artefatos em diretórios temporários; a restrição de somente leitura foi preservada.
- A biblioteca `jsonschema` **não está instalada** e não foi instalada. Portanto, não houve validação independente por biblioteca externa; o contrato foi verificado por implementação própria do auditor.

## 3. Integridade

| Verificação | Resultado |
|---|---|
| Linhas do JSONL | 1036 |
| JSON inválido | 0 |
| Violações do contrato (validador independente) | 0 |
| `task_id` únicos | Sim |
| `prompt` exatos únicos | Sim |
| Respostas e rubricas não vazias | Sim |
| `source_ids` e proveniência preenchidos | Sim |
| Hashes em `hashes.txt` conferem com arquivos reais | Sim |
| Hash do dataset no manifesto confere | Sim: `139d40d8fa8ad8ec0e295d4520d7d4af2e9e099810d9fafe76aab072b28c0bc9` |
| Hash de `hashes.txt` no manifesto confere | Sim |
| Catálogos e manifesto coerentes | Sim, exceto o achado AUD-003 |
| Schema original `afd-v4-1` | Hash `C0233EA5…`, inalterado |

Campos nulos foram examinados: `realization_id`/`parent_instance_id` nulos apenas em categorias sem realização ou pai EQ; `instance_id` nulo apenas em compostos; `variant_id`/`transformation_id` nulos quando inaplicáveis. Nenhum campo obrigatório ausente.

## 4. Quantitativos independentes

Recalculados diretamente dos 1036 registros:

| Categoria | Obtido |
|---|---:|
| `regular_com_afd` | 576 |
| `EQ` | 8 |
| `conceitual_sem_afd` | 144 |
| `fundamento` | 92 |
| `portador_erro` | 168 (`k = 0`) |
| `composta` | 48 |
| Total | 1036 |

Splits: `train` 384, `validation` 184, `test_structural` 288, `test_conceptual` 180. Subtotais sem compostos recomputados: 384, 184, 240, 180; total principal 988; total geral 1036. Catálogos: 96 regulares, 8 pais EQ, 24 conceituais; 96 + 16 + 8 realizações (as 8 auxiliares não entram nos 112 oficiais, conforme decisão documentada).

Os números estão corretos e consistentes com o manifesto e os relatórios.

## 5. Auditoria semântica

### 5.1 Tarefas regulares

- 576 tarefas; seis códigos por realização (96 realizações × 6).
- Respostas de simulação S1/S2/S3 recomputadas com `AFDCanonico.simular`: 0 divergências.
- Componentes de construção conferidos com o AFD: 0 divergências.
- As três simulações têm palavras distintas em todas as 96 realizações: 0 casos de repetição.
- **Problema:** nenhum dos 576 prompts contém o AFD, a definição semântica ou os parâmetros. O prompt traz apenas `Instancia <id>.` seguido da instrução. O AFD e os parâmetros estão somente em `metadata`. Ver AUD-001.

### 5.2 Equivalência

- 8 pares; equivalência recalculada pelos verificadores da Fase 1: 8/8 equivalentes, 0 contraexemplos.
- Todos os pares usam T3 e são estruturalmente distintos (Q/F/delta diferem): 0 pares estruturalmente idênticos.
- Respostas de referência corretas (afirmam equivalência com base na ausência de contraexemplo).
- **Problema:** os prompts não contêm os dois AFDs; apenas o `instance_id` do pai. Ver AUD-001.

### 5.3 Fundamentos

- 23 IDs ativos, 92 formulações, 4 por átomo; FND22 ausente.
- Divergência entre IDs do dataset e da tabela do catálogo: 0.
- Cada prompt contém a formulação correspondente; rubricas contêm o critério do catálogo.
- Nenhuma formulação duplicada entre átomos.
- Splits por átomo consistentes (48/16/16/12).

### 5.4 Tarefas conceituais CC1–CC6

- 144 tarefas, 24 instâncias reservadas, 24 por categoria CC.
- Nenhuma tarefa possui chave `afd` em metadata; nenhum prompt menciona `Q0`, `delta` ou transição.
- Respostas derivadas da descrição da família e dos parâmetros.
- Distinção entre categorias existe nas rubricas, mas as respostas de referência são idênticas entre CC1–CC6 para a mesma instância (texto descritivo), o que reduz a discriminação pedagógica. Classificado como médio em AUD-005.

### 5.5 Erros

- 168 tarefas, 12 códigos distintos, distribuição 96/24/24/24.
- Todas as mutações produzem o código declarado; todas as correções são documentos válidos; nenhum prompt omite o documento inválido.
- 84/168 documentos possuem **erros estruturais secundários** além do principal (por exemplo, `ALFABETO_VAZIO` implica `SIMBOLO_FORA_DO_ALFABETO`). O prompt pede o "erro principal", o que mitiga o problema, mas a resposta e a rubrica não declaram os secundários. Ver AUD-004.

### 5.6 Compostos

- 48 tarefas, 8 pares, seis códigos por par.
- Todas as origens pertencem ao split `test_structural`; nenhuma origem aparece em train, validation ou test_conceptual.
- Operação registrada: `comparacao_semantica_sem_afd`; nenhum AFD composto; nenhuma operação booleana F12.
- **Problema:** os prompts de 40/48 tarefas trazem apenas os IDs das instâncias, sem as definições/alfabetos/parâmetros necessários para responder. Ver AUD-001.

## 6. Auditoria de equivalência

Recomputação independente confirmou 8/8 pares equivalentes, todos com T3 e diferença estrutural real. Nenhuma resposta incorreta. Sem achados negativos além da insuficiência do prompt.

## 7. Fundamentos

Conferidos diretamente contra o catálogo: 23 átomos, formulações e critérios correspondentes, FND22 ausente, nenhuma duplicação. Sem achados negativos.

## 8. Erros

Confirmados 12 tipos semanticamente distintos e verificáveis. Achado AUD-004 sobre erros secundários; demais verificações aprovadas.

## 9. Compostos

Origem, dependência e proveniência corretas; sem contorno de F12 e sem vazamento por origem. Achado AUD-001 sobre insuficiência de prompt.

## 10. Vazamento e similaridade

- Instâncias em múltiplos splits: **0**.
- Realizações com tarefas em múltiplos splits: **0**.
- Pares EQ divididos: **0**.
- Fontes de compostos em outros splits: **0**.
- Duplicatas exatas de prompt: **0**.
- Após normalização (removendo IDs e palavras), apenas **306 prompts únicos** entre 1036; **48 templates normalizados repetidos**. Exemplos: 288 prompts de simulação com o mesmo template, 96 de construção, 96 de interpretação, 96 de validação.
- 42.585 pares de prompts em splits diferentes com Jaccard ≥ 0,75. Isso é **similaridade legítima de template**, não vazamento confirmado, porque os templates são reutilizados de forma intencional. Porém, como os dados que distinguem as tarefas estão apenas em `metadata`, essa similaridade se torna problemática em combinação com AUD-001.
- Respostas normalizadas: 151 únicas; 88 grupos duplicados. Maior grupo: 96 respostas idênticas de validação.
- Exceção dos auxiliares de erro: 8 AFDs auxiliares aparecem apenas em metadata de tarefas de erro `test_conceptual`; não aparecem em prompts或respostas. Não há contaminação de instâncias, mas há inconsistência de catálogo (AUD-003).

Classificação: **vazamento confirmado: nenhum**; **risco de vazamento: alto**, dependente da decisão de como metadata será injetada no treinamento; **similaridade legítima: sim, para templates**.

## 11. Diversidade

- Famílias regulares: 72 tarefas por família — equilíbrio perfeito, mas sem variação de peso.
- Estados: 1 a 5, média 3,28.
- Alfabetos: 246 com 2 símbolos, 330 com 3.
- Comprimento das palavras simuladas: 0 a 4, média 1,06 — baixa diversidade de dificuldade.
- Prompts normalizados únicos: 306/1036.
- Respostas normalizadas únicas: 151/1036.
- Categorias CC possuem respostas idênticas por instância, diferindo apenas pela rubrica.

A diversidade estrutural é aceitável para um primeiro dataset, mas a diversidade lexical e de dificuldade é limitada.

## 12. Reprodutibilidade

Não houve regeneração nesta auditoria. Inspeção estática: enumeração ordenada por `instance_id` SHA-256 canônico, saídas serializadas com `sort_keys=True`, nenhum uso de `random`, `uuid`, `time` ou `hash()` do Python no pacote Fase 3. Hashes do manifesto conferem com os arquivos. O manifesto registra decisões, splits, contagens e hashes de todos os artefatos determinísticos. Dependências externas: apenas biblioteca padrão e módulos já existentes do projeto.

Reprodutibilidade **fortemente indicada pela inspeção estática e pelos hashes**, mas não confirmada por nova execução nesta auditoria, conforme a restrição de somente leitura.

## 13. Compatibilidade e preservação

- 115 testes das Fases 1/2 e testes clássicos: OK.
- Schema original `afd-v4-1` inalterado (`C0233EA5…`).
- Famílias reservadas continuam sem builders concretos.
- FND22 não reintroduzido.
- V1, V2 e V3 não foram modificadas; nenhum artefato protegido foi acessado.
- Status Git comparado antes e depois: inalterado, exceto pela criação deste relatório.

## 14. Achados classificados

### AUD-001 — CRÍTICO — Prompts insuficientes para tarefas que dependem de AFD ou definição

- **Arquivos/registros:** 576 regulares, 8 EQ, 40 compostos; exemplos `F3-REG-F01_09de236f57f057f3::V0-CONSTRUCAO`, `F3-EQ-F01_97353cf112418d38`, `F3-COMP-02-COMP_ALFABETO`.
- **Evidência:** `prompts_regulares_com_documento_afd = 0/576`; `prompts_eq_com_documento_afd = 0/8`; prompt de construção: “Instancia … Apresente os componentes estruturais Q, Sigma, Q0, F…”; AFD e parâmetros existem apenas em `metadata`.
- **Impacto:** a resposta de referência não pode ser derivada da entrada fornecida. Treinamento produziria memorização ou adivinhação e a avaliação perderia validade.
- **Recomendação:** incluir o AFD/definição no texto do prompt (ou definir adapter documentado que injete `metadata` na mensagem do usuário) e regenerar.
- **Bloqueia treinamento:** **Sim**.

### AUD-002 — ALTO — Contrato não define formato de mensagens nem adapter de treinamento

- **Arquivos:** `configs/v4-fase3-dataset.schema.json`, `src/geradores_v4/fase3/dataset.py`, nenhum adapter encontrado.
- **Evidência:** schema exige `prompt`, não `messages`; nenhum código do projeto consome `reference_answer` ou monta entradas de treino a partir destes registros.
- **Impacto:** não há contrato reproduzível para transformar o dataset em exemplos de treinamento; a forma de usar `metadata` fica implícita.
- **Recomendação:** definir explicitly o adapter `record → messages`, incluindo o que entra no user content, e versioná-lo no manifesto.
- **Bloqueia treinamento:** **Sim**.

### AUD-003 — MÉDIO — Referências de AFDs auxiliares ausentes no catálogo de instâncias

- **Registros:** 24 tarefas `portador_erro` em `test_conceptual`.
- **Evidência:** `source_ids` como `F01_a3013508100ce694`; esses IDs existem em `catalogo_realizacoes.json → aux_erro[].instance_id`, mas não em `catalogo_instancias.json`.
- **Impacto:** junção dataset ↔ catálogo de instâncias falha para essas tarefas; rastreabilidade depende de second catálogo.
- **Recomendação:** incluir as 8 instâncias auxiliares em `catalogo_instancias.json` com papel explícito, ou trocar `source_ids` pelos `realization_id`s auxiliares.
- **Bloqueia treinamento:** Não.

### AUD-004 — MÉDIO — Erros secundários não declarados

- **Registros:** 84/168 portadores de erro.
- **Evidência:** mutação `ALFABETO_VAZIO` gera também `SIMBOLO_FORA_DO_ALFABETO`; exemplo `F3-ERR-ALFABETO_VAZIO-test_conceptual-1`.
- **Impacto:** resposta e rubrica citam apenas o erro principal; avaliação pode penalizar respostas corretas que mencionem erros adicionais.
- **Recomendação:** registrar `erros_secundarios` em metadata e incluí-los na resposta/rubrica, ou isolar a mutação.
- **Bloqueia treinamento:** Não.

### AUD-005 — MÉDIO — Baixa diversidade lexical e respostas quase idênticas

- **Registros:** todo o dataset; 306 prompts normalizados únicos, 151 respostas normalizadas únicas, 88 grupos de respostas duplicadas.
- **Evidência:** template de simulação repetido 288 vezes; resposta de validação idêntica 96 vezes; CC1–CC6 compartilham a mesma resposta por instância.
- **Impacto:** risco de memorização de template; agravado por AUD-001.
- **Recomendação:** após corrigir a entrada, reavaliar diversidade e tornar as respostas específicas por categoria.
- **Bloqueia treinamento:** Não isoladamente.

### AUD-006 — BAIXO — Validação independente de JSON Schema não executada

- **Evidência:** `jsonschema` não disponível; validação feita por implementação própria.
- **Impacto:** limitação de auditoria, não evidência de falha.
- **Recomendação:** instalar/hoje autorizada e executar validação externa quando permitido.
- **Bloqueia treinamento:** Não.

### AUD-007 — INFORMATIVO — Reprodutibilidade não reexecutada

- **Evidência:** restrição de somente leitura; inspeção estática e hashes consistentes.
- **Impacto:** nenhum negativo; apenas limitação metodológica.
- **Recomendação:** registrar hash de uma segunda geração em documentação de rotina.
- **Bloqueia treinamento:** Não.

## 15. Veredito

**C — NÃO APROVADO para preparação do treinamento.**

Os bloqueios AUD-001 (CRÍTICO) e AUD-002 (ALTO) impedem que o dataset seja usado como base de treinamento confiável: a entrada não contém a informação necessária para produzir as respostas de referência, e não há contrato para injetar `metadata` na mensagem de treinamento. Os demais achados são corrigíveis sem reabrir decisões aprovadas.

A aprovação aqui recusada é apenas do dataset para preparação de treinamento. Não envolve desempenho de modelo, treinamento executado ou inferência.

## 16. Recomendações priorizadas

1. Definir e versionar o adapter `record → messages`, incluindo AFD/definição no user content para regulares, EQ e compostos (AUD-001/002).
2. Regenerar o dataset com o contrato corrigido e repetir a auditoria de integridade, quantitativos e prompt-bootstrapping.
3. Incluir instâncias auxiliares no catálogo de instâncias ou trocar `source_ids` por `realization_id` (AUD-003).
4. Declarar erros secundários em metadata, resposta e rubrica (AUD-004).
5. Reavaliar diversidade e diferenciar respostas por categoria CC após a correção da entrada (AUD-005).
6. Executar validação externa com `jsonschema` quando a instalação for autorizada (AUD-006).

**Estado Git:** inicial e final idênticos quanto às alterações preexistentes; nenhum commit, push, reset, checkout, treinamento, inferência ou regeneração foi executado nesta auditoria.
