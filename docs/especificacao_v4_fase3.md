# Especificação Técnica — FormaisAutoQwen V4 — Fase 3

## 1. Objetivo e escopo

Esta especificação formaliza a Fase 3 do FormaisAutoQwen V4: materialização futura de instâncias semânticas, realizações concretas de AFD, tarefas com AFD, tarefas conceituais sem AFD, fundamentos, compostos, portadores de erro, splits e manifestos.

Escopo documental. Esta especificação **não autoriza implementação**, não gera instâncias, AFDs, tarefas, exemplos, splits ou datasets e não altera código existente.

### Convenções de classificação

- **[APROVADO]** — decisão explicitamente aprovada pelo responsável pelo projeto.
- **[CÓDIGO ATUAL]** — regra verificável no código existente da Fase 2.
- **[REGISTRO DO PLANEJAMENTO]** — quantitativo já planejado cujo catálogo ou distribuição ainda precisa ser formalizado.
- **[PROPOSTA PENDENTE]** — proposta desta especificação que depende de aprovação.
- **[PENDÊNCIA BLOQUEANTE]** — decisão necessária antes de iniciar a implementação da Fase 3.

---

## 2. Decisão aprovada — Alternativa B

**[APROVADO]** A separação estrita entre famílias liberadas e famílias reservadas é adotada.

As famílias reservadas são:

- F03 — comprimento limitado;
- F10 — posição fixa;
- F11 — repetição exata;
- F12 — combinações booleanas.

**[APROVADO]** Essas famílias:

1. não terão construtores nesta fase;
2. não produzirão AFDs concretos;
3. não participarão de treinamento ou validação como realizações de AFD;
4. serão utilizadas exclusivamente no conjunto conceitual de teste;
5. terão suas tarefas classificadas separadamente das tarefas que exigem AFD;
6. não receberão exceções de construção nesta fase.

**[APROVADO]** As 24 instâncias reservadas produzirão seis tarefas conceituais cada, totalizando **144 tarefas conceituais sem AFD**.

**[CÓDIGO ATUAL]** Essa decisão é compatível com `src/geradores_v4/params.py:69-70`, que rejeita famílias reservadas, e com `src/geradores_v4/builders.py:222-225`, que registra construtores apenas para F01, F02, F04, F05, F06, F07, F08 e F09.

---

## 3. Definições das categorias

### 3.1 Instância semântica liberada

Instância parametrizada de uma família liberada, identificada por `ParametrosSemanticos.instance_id`. Pode ser materializada como AFD concreto pelos construtores existentes.

### 3.2 Instância semântica reservada / instância conceitual

Instância parametrizada de uma família reservada. Permanece conceitual: define o conteúdo da tarefa, mas não gera AFD concreto nesta fase.

### 3.3 Realização regular concreta de AFD

Documento `afd-v4-1` concreto, determinístico e validável, derivado de uma instância liberada.

**[CÓDIGO ATUAL]** `src/geradores_v4/builders.py:245` registra `realization_id = f"{instance_id}::V0"` para o AFD-base construído. `src/geradores_v4/families.py:32,39,53,60,67,74,81,88` declara tuplas de variantes para as oito famílias liberadas, mas não implementa um gerador que transforme uma instância em cinco realizações V0–V4. `src/geradores_v4/transforms.py:101-104,107-121,124-199,202-237` materializa T1, T2a, T2b, T3 e T4 com identificadores derivados de `_T1`, `_T2a`, `_T2b`, `_T3` e `_T4`, não de `V1`–`V4`.

**[PENDÊNCIA BLOQUEANTE]** O quantitativo aprovado é de **96 realizações regulares concretas**, não 480. A interpretação recomendada é:

1. cada uma das 96 instâncias regulares gera **uma realização-base**;
2. `V0`–`V4` rotulam configurações estruturais possíveis ou atribuídas a essa base;
3. as variantes não multiplicam automaticamente a contagem de 96;
4. transformações T1–T4 produzem AFDs derivados com proveniência própria, mas sua relação exata com os rótulos V1–V4 ainda precisa ser formalizada.

**[PROPOSTA PENDENTE]** Manter uma realização por instância regular e usar `variant_id` como atributo da realização, não como multiplicador. Impacto: preserva 96 realizações regulares, 112 realizações concretas e 728 tarefas. Se V0–V4 fossem interpretadas como cinco realizações por instância, o total seria `96 × 5 = 480`, contrariando os quantitativos aprovados; essa interpretação não pode ser adotada sem revisão explícita do plano.

### 3.4 Realização EQ

**[APROVADO]** Realização concreta de AFD derivada de uma instância-pai de equivalência.

- Existem **8 instâncias-pai EQ**.
- Cada instância-pai origina **um par de AFDs equivalentes**.
- Existem **16 realizações EQ**.
- Cada par gera **uma tarefa EQ**.
- Existem **8 tarefas EQ** no total.
- As duas realizações do mesmo par permanecem juntas em `test_structural`.
- As realizações EQ **não recebem automaticamente** as seis tarefas regulares descritas na seção 4.3.

**[PROPOSTA PENDENTE]** A tarefa EQ deve ser descrita como comparação de equivalência entre os dois AFDs do mesmo par. Rubrica, template, critérios de pontuação e formato de resposta não estão aprovados e devem permanecer como pendências.

### 3.5 Tarefa regular com AFD

Tarefa derivada de uma realização concreta de AFD. Exige acesso ao AFD para gerar a resposta de referência e para auditoria.

### 3.6 Tarefa conceitual sem AFD

Tarefa derivada de uma família reservada. Não possui AFD concreto, não é contabilizada como tarefa de realização regular e permanece exclusivamente em `test_conceptual`.

### 3.7 Tarefa de fundamento

Tarefa conceitual sobre definições e propriedades gerais de AFDs. Não depende de uma família reservada.

### 3.8 Tarefa composta

**[APROVADO]** Tarefa derivada de combinações planejadas. O total previsto é de 8 instâncias e 48 tarefas.

**[APROVADO]** F12 permanece reservada. A categoria de compostos não pode ser usada para contornar essa decisão: nenhum construtor, exceção, operação ou instância de exemplo poderá implementar indiretamente combinações booleanas equivalentes a F12 sem autorização e especificação próprias.

**[PENDÊNCIA BLOQUEANTE]** Operações permitidas, famílias de origem, dependências, oito instâncias compostas e distribuição por split não foram formalizados. Não devem ser inventados nesta especificação.

### 3.9 Portador de erro

Documento propositalmente inválido ou semanticamente inconsistente, usado para avaliar diagnóstico de erro. **[PENDÊNCIA BLOQUEANTE]** A lista dos 12 tipos ainda precisa ser formalizada.

---

## 4. Quantitativos oficiais

### 4.1 Instâncias semânticas

**[APROVADO]**

```text
8 famílias liberadas × 13 instâncias = 104 instâncias liberadas
4 famílias reservadas × 6 instâncias = 24 instâncias conceituais
Total de instâncias semânticas = 128
```

Cada família liberada possui:

```text
12 instâncias regulares + 1 instância-pai EQ = 13
```

Logo:

```text
8 × 12 = 96 instâncias regulares
8 × 1 = 8 instâncias-pai EQ
96 + 8 = 104 instâncias liberadas
```

### 4.2 Realizações concretas de AFD

**[APROVADO]**

```text
96 realizações regulares concretas
8 pares EQ × 2 realizações = 16 realizações EQ
Total de realizações concretas = 96 + 16 = 112
```

As 24 instâncias reservadas **não entram nessa contagem**.

**[IMPORTANTE]** O número 96 não deve ser multiplicado por cinco por causa de V0–V4. A relação entre variantes estruturais e a realização-base está registrada na seção 3.3 como pendência bloqueante.

### 4.3 Tarefas regulares com AFD

As seis tarefas regulares por realização concreta são:

1. Interpretação;
2. Construção;
3. Simulação S1;
4. Simulação S2;
5. Simulação S3;
6. Validação.

**[APROVADO]**

```text
96 realizações regulares × 6 tarefas = 576 tarefas regulares com AFD
8 pares EQ × 1 tarefa = 8 tarefas EQ
24 instâncias conceituais × 6 tarefas = 144 tarefas conceituais sem AFD

Total de tarefas de autômato/conceituais = 576 + 8 + 144 = 728
```

**[APROVADO]** As 144 tarefas conceituais não devem ser classificadas como tarefas de realização regular nem como tarefas com AFD.

**[APROVADO]** As 8 tarefas EQ são comparações de equivalência entre os dois AFDs de cada par. Elas não são seis tarefas regulares aplicadas a cada uma das 16 realizações EQ.

### 4.4 Fundamentos

**[REGISTRO DO PLANEJAMENTO]**

```text
23 átomos × 4 formulações = 92 tarefas de fundamentos
```

Distribuição sincronizada:

```text
train 48 / validation 16 / test_structural 16 / test_conceptual 12
```

**[REGISTRO DO PLANEJAMENTO]** Os números acima foram atualizados após a exclusão de FND22 do catálogo de fundamentos. A decisão de escopo foi confirmada pelo professor: o conteúdo "AFD e gramáticas regulares" não é necessário para a entrega, e o prazo curto motiva a redução. A exclusão é priorização do projeto, não incorreção matemática do conteúdo.

**[PENDÊNCIA BLOQUEANTE]** O catálogo dos 23 átomos precisa ser formalizado. Átomos ausentes não devem ser inventados.

### 4.5 Compostos

**[REGISTRO DO PLANEJAMENTO]**

```text
8 instâncias × 6 tarefas = 48 tarefas compostas
```

**[PENDÊNCIA BLOQUEANTE]** As oito instâncias compostas e a distribuição por split precisam ser formalizadas. Compostos não devem ser inventados.

### 4.6 Portadores de erro

**[REGISTRO DO PLANEJAMENTO]**

Plano máximo:

```text
12 tipos × (8 treino + 2 validação + 2 teste estrutural + 2 teste conceitual)
12 × 14 = 168 portadores
```

Fallback por tipo:

```text
4 treino + 2 validação + 2 teste estrutural + 2 teste conceitual = 10 portadores
```

Definição de `k`:

```text
k = quantidade de tipos de erro que utilizam fallback
```

Fórmula:

```text
total_erros = 168 - 4k
```

Intervalo:

```text
k = 0  → 168 portadores
k = 12 → 120 portadores
```

**[PENDÊNCIA BLOQUEANTE]** A lista dos 12 tipos de erro precisa ser formalizada. Tipos e portadores não devem ser inventados.

---

## 5. Distribuição por split

**[APROVADO]**

### Distribuição completa conhecida, sem compostos

| Split | Tarefas regulares AFD | Tarefas EQ | Tarefas conceituais reservadas | Fundamentos | Portadores de erro | Subtotal sem compostos |
|---|---:|---:|---:|---:|---:|---:|
| train | 240 | 0 | 0 | 48 | `96 - 4k` | `384 - 4k` |
| validation | 144 | 0 | 0 | 16 | 24 | 184 |
| test_structural | 192 | 8 | 0 | 16 | 24 | 240 |
| test_conceptual | 0 | 0 | 144 | 12 | 24 | 180 |
| **Total** | **576** | **8** | **144** | **92** | **`168 - 4k`** | **`988 - 4k`** |

Realizações correspondentes, mantidas para rastreabilidade:

| Split | Realizações regulares | Realizações EQ |
|---|---:|---:|
| train | 40 | 0 |
| validation | 24 | 0 |
| test_structural | 32 | 16 |
| test_conceptual | 0 | 0 |
| **Total** | **96** | **16** |

Conferência:

```text
40 + 24 + 32 = 96 realizações regulares
16 realizações EQ
240 + 144 + 192 = 576 tarefas regulares
8 tarefas EQ
576 + 8 + 144 = 728 tarefas de autômato/conceituais

Subtotais sem compostos:
train: 240 + 48 + (96 - 4k) = 384 - 4k
validation: 144 + 16 + 24 = 184
test_structural: 192 + 8 + 16 + 24 = 240
test_conceptual: 144 + 12 + 24 = 180
total: 988 - 4k
```

**[PROPOSTA PENDENTE]** As 48 tarefas compostas ainda não têm distribuição aprovada por split. Portanto, nenhum subtotal acima inclui compostos e nenhum total por split é definitivo até essa decisão.

**[IMPORTANTE]** `test_conceptual` não contém apenas tarefas conceituais reservadas. Contém as 144 tarefas das famílias reservadas, além de 12 fundamentos e 24 portadores de erro no plano máximo. Não classificar automaticamente todos os registros desse split como tarefas conceituais reservadas.

### Regras de isolamento

**[APROVADO]**

1. As oito instâncias-pai EQ permanecem em `test_structural`, com suas duas realizações no mesmo split.
2. As 24 instâncias reservadas permanecem exclusivamente em `test_conceptual`.
3. Famílias reservadas não podem aparecer em `train` nem em `validation`.
4. Nenhuma tarefa conceitual pode ser rotulada como tarefa regular com AFD.
5. Nenhuma realização concreta pode ser atribuída a uma família reservada.
6. Agrupamento por instância, variante, template e identidade deve impedir vazamento entre splits.
7. Versões transformadas do mesmo AFD não podem cruzar splits.
8. Tarefas derivadas da mesma instância regular devem permanecer juntas, exceto o par EQ controlado.

---

## 6. Fórmulas e totais gerais

### Total principal

No plano máximo de erros:

```text
tarefas automato/conceituais = 728
fundamentos = 92
erros = 168
total_principal = 728 + 92 + 168 = 988
```

**[IMPORTANTE]** No plano máximo, `988` inclui **168** portadores de erro e **não inclui** as 48 tarefas compostas.

Com fallback:

```text
total_principal(k) = 728 + 92 + (168 - 4k) = 988 - 4k
```

### Total geral

```text
total_geral = total_principal + compostos
```

Plano máximo:

```text
total_geral = 988 + 48 = 1036
```

Com fallback:

```text
total_geral(k) = (988 - 4k) + 48 = 1036 - 4k
```

Quando todos os 12 tipos usam fallback:

```text
k = 12
erros = 168 - 48 = 120
total_principal = 988 - 48 = 940
total_geral = 1036 - 48 = 988
```

**[IMPORTANTE]** O valor `988` pode aparecer em duas composições diferentes:

```text
plano máximo, sem compostos: 728 + 92 + 168 = 988
fallback total, com compostos: 728 + 92 + 120 + 48 = 988
```

Essas composições não devem ser confundidas.

---

## 7. Proposta de taxonomia CC1–CC6 para tarefas conceituais

**[PROPOSTA PENDENTE — não aprovada]** A taxonomia a seguir organiza o formato das 144 tarefas conceituais sem AFD. Ela não define as 144 perguntas e não implementa famílias reservadas.

| Código | Categoria | Objetivo pedagógico | Raciocínio esperado | Pode solicitar | Não pode solicitar | Critérios mínimos de resposta correta | Risco de sobreposição | Como permanecer sem AFD |
|---|---|---|---|---|---|---|---|---|
| CC1 | Definição formal | Reconhecer a caracterização matemática de um conceito reservado | Recuperação e precisão definicional | Componentes, restrições e convenção da família | Simulação, construção ou referência a estados/transições | Definir o conceito sem inventar exemplos concretos; usar apenas parâmetros semânticos | CC2, se a resposta virar identificação de mecanismo | Input contém apenas enunciado conceitual e parâmetros; nenhum AFD |
| CC2 | Identificação de mecanismo | Distinguir o mecanismo semântico da família reservada | Classificação conceitual | Nomear e justificar o mecanismo, comparando com outros mecanismos | Pedir δ, Q, tabela ou AFD construído | Identificar o mecanismo e explicar por que ele difere dos demais | CC1, CC3 e CC5 | Comparar descrições abstratas, sem diagramas ou transições |
| CC3 | Classificação estrutural | Raciocinar sobre propriedades abstratas da linguagem | Análise de propriedades globais | Finitude, periodicidade, limitação, dependência de posição, composicionalidade | Contar estados, nomear transições ou interpretar diagramas | Classificar corretamente a propriedade e justificar pela definição | CC2 e CC4 | Propriedades derivadas dos parâmetros semânticos, não de um AFD |
| CC4 | Análise de propriedades | Inferir consequências de uma propriedade | Raciocínio dedutivo | Implicações da definição para aceitação/rejeição em termos gerais | Simular palavras específicas em um AFD | Conclusão coerente com a definição, sem depender de execução | CC3 e CC6 | Perguntas sobre consequências teóricas, não sobre execução em autômato |
| CC5 | Comparação conceitual | Diferenciar duas famílias conceituais | Comparação e contraste | Semelhanças, diferenças e limites entre mecanismos | Comparar AFDs concretos ou tabelas | Comparar definições dos mecanismos e evitar confusão conceitual | CC2 e CC3 | Comparar descrições e parâmetros abstratos |
| CC6 | Resolução conceitual | Aplicar teoria a uma pergunta abstrata | Resolução de problema teórico | Responder e justificar uma questão sobre a família reservada | Construir AFD, simular palavra ou corrigir autômato | Resposta correta, justificativa conceitual e ausência de artefato concreto | CC4 | Enunciado formulado apenas com conceitos e propriedades |

**[PROPOSTA PENDENTE]** Associar uma tarefa de cada categoria CC1–CC6 a cada uma das 24 instâncias conceituais preserva a conta aprovada:

```text
24 instâncias × 6 categorias = 144 tarefas conceituais
```

**[PENDÊNCIA BLOQUEANTE]** A associação, os formatos de pergunta, as rubricas e os critérios pedagógicos dependem de aprovação explícita. Nenhuma categoria deve ser promovida a aprovada sem autorização.

**[APROVADO]** Independentemente da aprovação da taxonomia, as tarefas conceituais não podem:

1. apresentar AFD concreto;
2. exigir construção de AFD;
3. depender de transições, estados ou diagramas de um autômato específico;
4. transformar-se em tarefa regular com AFD;
5. implementar indiretamente família reservada por meio de exemplos concretos;
6. confundir conhecimento conceitual com execução de procedimentos sobre AFDs.

---

## 8. Compatibilidade com o código atual

### Regras já existentes e compatíveis com a Alternativa B

**[CÓDIGO ATUAL]**

- `families.py:4-5` — famílias reservadas não possuem construtor nesta fase.
- `families.py:43-49, 92-112` — F03, F10, F11 e F12 estão marcadas como reservadas.
- `params.py:69-70` — famílias reservadas são rejeitadas na validação de parâmetros.
- `builders.py:222-225` — construtores existem apenas para as oito famílias liberadas.
- `tests/test_geradores_v4.py:190-194` — teste confirma rejeição de família reservada.
- `builders.py:245` —AFD-base recebe `realization_id = <instance_id>::V0`.
- `families.py:32,39,46,53,60,67,74,81,88,95,102,109` — variantes são declaradas por família, mas não há mapeamento implementado de V1–V4 para transformações.
- `transforms.py:101-104,107-121,124-199,202-237` — transformações geram identificadores derivados de `_T1`, `_T2a`, `_T2b`, `_T3` e `_T4`, não `V1`–`V4`.

### Incompatibilidade a corrigir em etapa posterior

**[CÓDIGO ATUAL — não modificar agora]**

`src/geradores_v4/plan_check.py` ainda codifica a aritmética anterior:

```python
realizacoes_regulares = len(liberadas) * 12 + len(reservadas) * 6  # 120
tarefas_regulares = realizacoes_regulares * 6                      # 720
```

Segundo a Alternativa B, a semântica correta é:

```text
realizações regulares concretas = 8 × 12 = 96
realizações EQ = 8 × 2 = 16
realizações concretas = 112
tarefas regulares com AFD = 96 × 6 = 576
tarefas EQ = 8
tarefas conceituais sem AFD = 24 × 6 = 144
total automato/conceitual = 728
```

**[PENDÊNCIA BLOQUEANTE]** A relação exata entre V0–V4 e as transformações T1–T4 não está implementada nem documentada como decisão aprovada. A seção 3.3 registra a interpretação recomendada e o impacto das alternativas.

**[PENDÊNCIA BLOQUEANTE]** `plan_check.py` e os testes relacionados deverão ser revisados em etapa posterior para refletir a Alternativa B. Nenhuma alteração deve ser feita nesta tarefa.

---

## 9. Rastreabilidade prevista

Cada artefato futuro deve permitir rastrear a origem até a decisão semântica que o produziu:

```text
família
  → instância semântica ou instância conceitual
  → artefato subjacente, quando houver
  → variante/transformação, quando aplicável
  → tarefa
  → exemplo
  → split
```

### 9.1 Categoria, tipo de artefato e split

**[PROPOSTA PENDENTE]** Distinguir três eixos independentes:

| Eixo | Finalidade | Valores previstos |
|---|---|---|
| `categoria_tarefa` | O que a tarefa avalia | `conceitual_sem_afd`, `regular_com_afd`, `EQ`, `fundamento`, `composta`, `portador_erro` |
| `tipo_artefato` | Objeto usado para produzir a tarefa | `afd_concreto`, `par_eq`, `descricao_conceitual`, `texto_fundamento`, `composicao_abstrata`, `documento_invalido` |
| `split` | Onde o exemplo é usado | `train`, `validation`, `test_structural`, `test_conceptual`, `test_composite` |

**[PROPOSTA PENDENTE]** `test_composite` só poderá existir após a distribuição dos compostos ser aprovada; o split e sua inclusão no dataset ainda não estão aprovados.

### 9.2 Identidades previstas

| Nível | Identificador | Aplicabilidade |
|---|---|---|
| Família | `family_id` | todas |
| Instância regular | `instance_id` | famílias liberadas |
| Instância conceitual | `concept_instance_id` | famílias reservadas |
| Instância-pai EQ | `parent_instance_id` | pares EQ |
| Realização regular | `realization_id` | tarefas regulares com AFD |
| Realização EQ | `realization_id` por AFD do par | tarefas EQ |
| Variante | `variant_id` | configuração estrutural, quando formalizada |
| Transformação | `transformation_id` | AFDs derivados por T1–T4 |
| Fundamento | `fundamento_id` | tarefas de fundamentos |
| Composto | `composite_id` | tarefas compostas |
| Portador de erro | `error_carrier_id` | portadores de erro |
| Tarefa | `task_id` | todas |
| Exemplo | `example_id` | todas |

### 9.3 Proveniência ilustrativa

**[PROPOSTA PENDENTE — não é esquema definitivo]** A estrutura abaixo ilustra os campos necessários, não um JSON Schema aprovado:

```json
{
  "family_id": "...",
  "categoria_tarefa": "regular_com_afd | conceitual_sem_afd | EQ | fundamento | composta | portador_erro",
  "tipo_artefato": "afd_concreto | par_eq | descricao_conceitual | texto_fundamento | composicao_abstrata | documento_invalido",
  "instance_id": null,
  "concept_instance_id": null,
  "parent_instance_id": null,
  "realization_id": null,
  "variant_id": null,
  "transformation_id": null,
  "fundamento_id": null,
  "composite_id": null,
  "error_carrier_id": null,
  "task_id": "...",
  "example_id": "...",
  "split": "...",
  "template_id": "...",
  "serializador_version": "...",
  "versao_gerador": "...",
  "hash_conteudo": "..."
}
```

**[IMPORTANTE]** `realization_id` não deve ser interpretado como `null` apenas para tarefas conceituais. Fundamentos, compostos e portadores de erro também podem não estar vinculados a uma única realização concreta. A semântica exata de nulos e referências cruzadas depende de aprovação do modelo de rastreabilidade.

**[PENDÊNCIA BLOQUEANTE]** Nenhum esquema JSON definitivo de metadados está aprovado nesta especificação.

---

## 10. Critérios de auditoria previstos

A futura Fase 3 deverá auditar:

1. contagens por família, instância, realização, tarefa, categoria e split;
2. ausência de construtores para famílias reservadas;
3. coerência de `realization_id` por categoria, sem exigir AFD para fundamentos, compostos, conceituais ou portadores de erro;
4. ausência de famílias reservadas em `train` e `validation`;
5. presença das 144 tarefas conceituais reservadas em `test_conceptual`, sem classificar todos os registros do split como conceituais;
6. pares EQ com duas realizações no mesmo split e uma tarefa EQ por par;
7. presença e distinção das seis categorias de tarefa: conceitual, regular, EQ, fundamento, composta e portador de erro;
8. duplicatas exatas e semânticas;
9. isomorfismo entre realizações em splits diferentes;
10. reutilização de instância, template ou resposta;
11. validade de portadores de erro e de suas correções;
12. hashes e manifesto;
13. conformidade com `configs/afd-v4-1.schema.json`;
14. consistência das fórmulas `988 - 4k` e `1036 - 4k`;
15. distinção entre total principal e total geral;
16. não distribuição arbitrária dos 48 compostos;
17. não implementação indireta de F12 pela categoria de compostos;
18. coerência da relação entre V0–V4 e a realização-base.

A validação independente com `jsonschema` padrão permanece pendente.

---

## 11. Decisões ainda pendentes

| Decisão | Classificação |
|---|---|
| Aprovar as seis categorias conceituais CC1–CC6 propostas | Bloqueante |
| Formalizar a associação uma tarefa CC por instância conceitual | Bloqueante |
| Formalizar a relação entre V0–V4, realização-base e transformações T1–T4 | Bloqueante |
| Definir rubrica, template e formato de resposta da tarefa EQ | Bloqueante |
| Formalizar catálogo dos 23 átomos de fundamentos | Bloqueante |
| Formalizar o catálogo dos 12 tipos de erro | Bloqueante |
| Definir operações, famílias de origem e dependências dos 8 compostos | Bloqueante |
| Garantir que compostos não implementem F12 indiretamente | Bloqueante |
| Definir distribuição dos 48 compostos por split | Bloqueante |
| Revisar `plan_check.py` e testes para Alternativa B | Bloqueante |
| Definir manifesto e esquema de rastreabilidade da Fase 3 | Bloqueante |
| Definir serialização textual de exemplos | Bloqueante |
| Confirmar política de fallback e registro de `k` | Bloqueante |
| Aprovar início da implementação da Fase 3 | Bloqueante |

---

## 12. Critérios de entrada para a implementação da Fase 3

A implementação só poderá começar quando:

1. a Alternativa B estiver registrada como decisão aprovada — já cumprido neste documento;
2. as categorias CC1–CC6 e a associação por instância conceitual forem aprovadas ou substituídas;
3. a relação entre V0–V4, realização-base e transformações T1–T4 estiver formalizada;
4. o formato e a rubrica da tarefa EQ estiverem aprovados;
5. o catálogo de átomos de fundamentos estiver formalizado;
6. o catálogo de tipos de erro estiver formalizado;
7. as instâncias compostas, operações permitidas, garantias anti-F12 e seus splits estiverem definidos;
8. `plan_check.py` e testes forem revisados para a Alternativa B;
9. o manifesto e o modelo de rastreabilidade forem aprovados;
10. a serialização textual de exemplos for aprovada;
11. a política de `k` for aprovada;
12. houver autorização explícita para iniciar a implementação.

---

## 13. Auditoria interna desta especificação

Conferências realizadas:

```text
96 × 6 = 576
8 × 1 = 8
24 × 6 = 144
576 + 8 + 144 = 728
40 + 24 + 32 = 96
16 realizações EQ
240 + 144 + 192 = 576
576 + 8 + 144 = 728
240 + 48 + (96 - 4k) = 384 - 4k
144 + 16 + 24 = 184
192 + 8 + 16 + 24 = 240
144 + 12 + 24 = 180
(384 - 4k) + 184 + 240 + 180 = 988 - 4k
(988 - 4k) + 48 = 1036 - 4k
168 - 4k, k ∈ [0,12]
k = 12 → erros 120, principal 940, geral 988
1036 - 4×12 = 988
```

Verificações conceituais:

- nenhuma família reservada foi apresentada como realização concreta de AFD;
- as 144 tarefas conceituais estão separadas das tarefas com AFD;
- `test_conceptual` contém 144 tarefas conceituais reservadas, 12 fundamentos e 24 portadores de erro no plano máximo;
- total principal e total geral foram distinguidos;
- a incompatibilidade atual de `plan_check.py` foi registrada sem alteração de código;
- propostas não aprovadas foram marcadas explicitamente.

Pontos tratados nesta edição:

- **A** — distribuição completa por split, com fundamentos, erros, subtotais e compostos pendentes;
- **B** — relação entre instância, AFD-base, V0–V4 e transformações marcada como pendência bloqueante, com interpretação recomendada;
- **C** — tarefa EQ formalizada como uma comparação por par, sem aplicar as seis tarefas regulares às realizações EQ;
- **D** — compostos proibidos de contornar F12 e mantidos como pendência;
- **E** — categorias de tarefa ampliadas para seis grupos, com distinção entre categoria, tipo de artefato e split;
- **F** — quantitativos sincronizados após a exclusão de FND22 do catálogo de fundamentos, por decisão de escopo do professor e prazo curto da entrega.

Não foi encontrada contradição interna na especificação.

---

## 14. Estado final

A especificação está documentalmente completa quanto à Alternativa B, mas contém pendências bloqueantes para a implementação.

**Não declarar Fase 3 pronta para implementação.**
