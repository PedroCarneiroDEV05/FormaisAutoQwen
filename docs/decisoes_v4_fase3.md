# Decisões técnicas e contratos — FormaisAutoQwen V4 Fase 3

Este documento registra as decisões efetivamente implementadas na Fase 3. Ele descreve o código existente, não uma proposta idealizada.

## 1. Decisões tomadas

1. **V0/V1–V4.** `V0` é a realização-base emitida por `builders.construir_com_proveniencia` (`<instance_id>::V0`). V1–V4 permanecem como rótulos/configurações declarados em `families.py`; não multiplicam automaticamente instâncias nem realizações. O campo `variant_id` do contrato registra essa configuração sem criar novos AFDs.
2. **T1–T4.** Transformações produzem AFDs derivados com `transformation_id` e proveniência própria. Elas não entram na contagem de 96 realizações regulares nem de 112 realizações concretas. T4 renomeia também símbolos; portanto é distinto do isomorfismo de mesmo alfabeto discutido em FND18.
3. **Catálogo determinístico.** Para cada família liberada são enumerados candidatos válidos a partir dos domínios de `params.py`, ordenados por `instance_id` (SHA-256 canônico). Os 12 primeiros são instâncias regulares; o 13º é a instância-pai EQ. Total: 96 regulares + 8 pais.
4. **Pares EQ.** O segundo membro de cada par é obtido por T3; os 8 pares foram efetivamente gerados com T3. Cada par foi verificado por `afds_equivalentes`; nenhum par foi aceito sem evidência de equivalência. Se T3 falhasse, o código tentaria T1 (fallback implementado, não utilizado nesta execução).
5. **Reservadas.** F03, F10, F11 e F12 continuam com 6 instâncias conceituais cada (24) e 6 tarefas por instância (144). Nenhuma delas possui builder ou AFD. `realization_id` é explicitamente nulo nessas tarefas.
6. **Fundamentos.** O catálogo de 23 átomos é lido diretamente de `docs/proposta_catalogo_fundamentos_v4.md`. FND22 não é reintroduzido. Cada átomo gera Q1–Q4 e mantém as quatro formulações no mesmo split.
7. **Erros.** 12 tipos semanticamente distintos foram derivados dos códigos estruturais do validador da Fase 1. Cada tipo foi aplicado por mutação única sobre um documento válido, com diagnóstico real e documento corrigido em metadados. Todos os tipos comportaram 8/2/2/2; portanto `k = 0` e não houve fallback.
8. **AFDs auxiliares de erro.** Além das 112 realizações, 8 AFDs auxiliares (`natureza = aux_erro`) foram construídos a partir de parâmetros não usados nas 96 instâncias regulares nem nos 8 pais EQ. Eles servem exclusivamente como documentos-base para portadores de erro do split `test_conceptual` e **não** entram em nenhum quantitativo de realização.
9. **Compostos.** Os 8 compostos são pares ordenados de instâncias regulares do split `test_structural`. A operação registrada é `comparacao_semantica_sem_afd`: seis tarefas conceituais por par, sem construir AFD composto e sem operações booleanas. Isso evita contornar F12 e evita duplicar tarefas de fundamentos.
10. **CC1–CC6.** As seis categorias foram aplicadas uma vez a cada uma das 24 instâncias reservadas, totalizando 144 tarefas. Associação determinística por `instance_id`; rubrica explícita por categoria; nenhuma tarefa exige AFD.

## 2. Contrato de dados

Arquivo: `configs/v4-fase3-dataset.schema.json`. Validador: `src/geradores_v4/fase3/esquema.py`.

Campos obrigatórios de cada registro:

| Campo | Significado |
|---|---|
| `task_id` | Identificador único da tarefa |
| `task_category` | `regular_com_afd`, `EQ`, `conceitual_sem_afd`, `fundamento`, `composta` ou `portador_erro` |
| `split` | `train`, `validation`, `test_structural` ou `test_conceptual` |
| `family_id` | Família de origem ou `FND` |
| `instance_id` | Instância semântica, quando aplicável |
| `parent_instance_id` | Instância-pai EQ, quando aplicável |
| `realization_id` | Realização concreta, quando aplicável |
| `variant_id` | Configuração estrutural (`V0`, transformação ou `AUX`) |
| `transformation_id` | T1–T4, quando aplicável |
| `task_code` | Código da categoria/tarefa |
| `source_ids` | Origens rastreáveis, sempre não vazio |
| `prompt` | Enunciado determinístico |
| `reference_answer` | Resposta derivada de verificador, simulador ou catálogo |
| `rubric` | Critério mínimo de correção |
| `metadata` | AFDs, parâmetros, diagnósticos e detalhes específicos |
| `provenance` | Papel, origem e regra de geração |

Regras adotadas:

- Categoria da tarefa, tipo de artefato e split são eixos independentes.
- `null` é usado apenas quando o campo é semanticamente inaplicável. Tarefas conceituais sem AFD nunca recebem `realization_id` fabricado.
- Nenhum campo obrigatório é omitido para esconder informação.
- `task_id` e `prompt` são únicos em todo o dataset (auditado por código).
- Respostas de referência são sempre reconstrutíveis a partir das ferramentas da Fase 1 ou dos catálogos aprovados.
- Rubricas são textos curtos e verificáveis; não são prompts completos de treinamento.

## 3. Estrutura dos dados

Artefatos gerados em `data/v4_fase3/`:

- `dataset.jsonl` — registros ordenados por `task_id`, uma linha por tarefa.
- `catalogo_instancias.json` — 96 regulares, 8 pais EQ, 24 conceituais.
- `catalogo_realizacoes.json` — 96 regulares, 16 EQ e 8 auxiliares de erro, com AFD e proveniência.
- `relatorio_quantitativos.json` — contagens, totais e fórmulas.
- `relatorio_validacao.json` — resultado da auditoria automática.
- `hashes.txt` — SHA-256 dos artefatos determinísticos.
- `manifest.json` — decisões, quantitativos, splits, hashes e resultado da auditoria.

## 4. Quantitativos efetivamente obtidos

| Categoria | Quantidade |
|---|---:|
| Tarefas regulares | 576 |
| Tarefas EQ | 8 |
| Tarefas conceituais reservadas | 144 |
| Tarefas de fundamentos | 92 |
| Portadores de erro (`k = 0`) | 168 |
| Tarefas compostas | 48 |
| Total principal | 988 |
| Total geral | 1036 |

Distribuição por split (sem compostos, conforme a especificação):

| Split | Regulares | EQ | Conceituais | Fundamentos | Erros | Subtotal sem compostos |
|---|---:|---:|---:|---:|---:|---:|
| train | 240 | 0 | 0 | 48 | 96 | 384 |
| validation | 144 | 0 | 0 | 16 | 24 | 184 |
| test_structural | 192 | 8 | 0 | 16 | 24 | 240 |
| test_conceptual | 0 | 0 | 144 | 12 | 24 | 180 |

As 48 tarefas compostas foram alocadas integralmente em `test_structural`, totalizando 288 nesse split no dataset final. Os subtotais acima permanecem “sem compostos”, conforme o contrato aprovado.

## 5. Política de equivalência

- Instância-pai por família liberada.
- Segundo AFD gerado por T3; verificação por BFS no produto da Fase 1.
- As duas realizações e a tarefa EQ permanecem em `test_structural`.
- A resposta de referência afirma equivalência apenas quando não há contraexemplo; nunca é inventada.

## 6. Política de erros

- 12 códigos estruturais distintos: `ESTADOS_VAZIO`, `ALFABETO_VAZIO`, `ESTADO_INICIAL_AUSENTE`, `MULTIPLOS_ESTADOS_INICIAIS`, `ESTADO_INICIAL_FORA_DE_Q`, `ESTADO_FINAL_FORA_DE_Q`, `TRANSICAO_EPSILON`, `TRANSICAO_ORIGEM_INVALIDA`, `TRANSICAO_DESTINO_INVALIDO`, `SIMBOLO_FORA_DO_ALFABETO`, `NAO_DETERMINISMO`, `TRANSICAO_AUSENTE`.
- Cada documento inválido é uma mutação única sobre um documento válido; o código verifica que o código esperado aparece no diagnóstico.
- Correção em metadados é o documento original válido.
- `k = 0` porque todos os tipos comportaram 8 instâncias de treino. O mecanismo de fallback está implementado e registrado, mas não foi necessário.

## 7. Política de compostos

- Operação: comparação semântica entre duas instâncias liberadas.
- Sem construtor composto, sem AFD composto e sem operadores booleanos.
- `source_ids` contém as duas instâncias de origem.
- Split: `test_structural`, o mesmo das realizações de origem.

## 8. Reprodução

```powershell
python -B -m unittest discover -s tests -p "test_*.py" -v
python -B -m src.geradores_v4.fase3.dataset --saida <diretorio_novo>
```

A geração exige diretório novo ou vazio. Para conferir reprodutibilidade, execute em dois diretórios distintos e compare `hashes.txt` ou o campo `artefatos.dataset.sha256` dos manifestos.

## 9. Limitações e pendências

- O validador do contrato implementa o subconjunto necessário do JSON Schema; não houve validação independente com a biblioteca `jsonschema` (também pendente desde a Fase 1).
- Os AFDs auxiliares de erro existem apenas como documentos-base de mutação e não são contabilizados como realizações.
- As variantes V1–V4 não possuem gerador próprio; são atributos declarados nas famílias que as suportam.
- As tarefas conceituais e os fundamentos dependem de rubricas curtas aprovadas nesta missão; não houve calibração com modelo.
- Nenhum treinamento ou inferência foi executado.
- Não foi acessado qualquer artefato protegido da V3.

## 10. Compatibilidade

As Fases 1 e 2 permaneceram funcionalmente intactas, com exceção estritamente necessária dos quantitativos em `plan_check.py` e das duas expectativas em `tests/test_geradores_v4.py`. Nenhum verificador, construtor, transformação, schema `afd-v4-1` ou modelo canônico foi reimplementado.
