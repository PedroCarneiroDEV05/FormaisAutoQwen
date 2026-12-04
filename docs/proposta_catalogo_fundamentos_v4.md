# Proposta do Catálogo de 23 Fundamentos — FormaisAutoQwen V4 — Fase 3

> **PROPOSTA PENDENTE DE APROVAÇÃO.**  
> Este documento não implementa a Fase 3, não gera as 92 tarefas finais, não cria AFDs concretos e não altera código, datasets, testes ou a especificação existente.

---

## 1. Objetivo e escopo

Propor um catálogo de **23 átomos de fundamentos** para a Fase 3 do FormaisAutoQwen V4, com duas camadas:

1. **Átomo de fundamento** — unidade conceitual estável sobre AFDs.
2. **Formulação de tarefa** — uma das quatro abordagens planejadas para avaliar o mesmo núcleo conceitual sem exigir AFD concreto.

O catálogo respeita:

```text
23 átomos × 4 formulações = 92 tarefas de fundamentos
train 48 / validation 16 / test_structural 16 / test_conceptual 12
```

Os fundamentos devem avaliar conhecimento teórico de AFD **sem depender da execução de um autômato específico**: sem estados nomeados, tabelas de transição, diagramas, simulação lexical ou construção dirigida por parâmetros de uma família concreta.

Não são incluídos conteúdos de AP, GLC, Forma Normal de Chomsky ou Forma Normal de Greibach.

---

## 2. Fontes e materiais consultados

| Fonte | Natureza da evidência | Uso nesta proposta | Limite |
|---|---|---|---|
| `docs/especificacao_v4_fase3.md:175-189` | Decisão de planejamento aprovada | Registro original de 24 × 4 = 96 e 48/16/16/16; catálogo revisado para 23 × 4 = 92 e 48/16/16/12 após exclusão de FND22 | Não valida matematicamente os conceitos |
| `docs/especificacao_v4_fase3.md:92-95` | Decisão de planejamento aprovada | Fundamento como tarefa conceitual, sem dependência de família reservada | Não define os átomos |
| `docs/especificacao_v4_fase3.md:360-388` | Proposta pendente | CC1–CC6 como eixo de formato conceitual, distinto dos átomos | Não é equivalência um-para-um com FND |
| `configs/afd-v4-1.schema.json:7-17,22-23,38-58,94-116` | Evidência de implementação | Conceitos formalizados no envelope: `Q`, `Σ`, `Q0`, `F`, `δ`, `epsilon_transitions`, `total`/`partial_implicit_sink` | Formaliza representação, não pedagogia |
| `src/verificadores_v4/validator.py:69-255` | Evidência de implementação | Erros estruturais e propriedades verificadas: inicial, finais, determinismo, completude, ε, contagem | Implementação não é validação matemática independente |
| `src/verificadores_v4/model.py:92-120,126-137` | Evidência de implementação da Fase 1 | Totalização por sumidouro determinístico não final; palavra vazia simulada com zero símbolos | Não é autoridade matemática externa |
| `src/geradores_v4/families.py:28-112` | Evidência de implementação | Escopo AFD; famílias liberadas e reservadas | Não autoriza conteúdo para famílias reservadas |
| `docs/decisoes_v4_fase1.md:15-21` | Decisão técnica de projeto | Normalização não mutante, ε como palavra, busca A/B, equivalência exata, T2a/T2b | Não é aprovação pedagógica dos fundamentos |
| `README.md:35-41` | Documentação pedagógica legada V3 | Conceitos já apresentados pelo motor simbólico: quíntupla, determinismo, completude, estados inalcançáveis, F = ∅, simulação | Base documental, não rubrica aprovada |
| `src/dataset_generator_v2.py:105-505` | Precedente pedagógico legado V2/V3 | Material conceitual anterior usado como apoio para vários átomos | Precedente não implica validação matemática nem aprovação V4 |

**Não foram consultados:** `data/v3_corrigida/test.jsonl`, artefatos protegidos de teste da V3, datasets finais, adaptadores ou resultados de treinamento.

Nenhuma fonte é tratada como validação matemática independente. Afirmações matemáticas abaixo são formulações padrão dos conceitos de AFD, registradas como proposta; quando uma afirmação depender de confirmação formal adicional, isso é marcado como pendente. Nenhum átomo é apresentado como aprovado apenas por aparecer no código. Todos os átomos abaixo são **propostas pendentes de aprovação**.

**Verificação direta da Fase 1 (FND04, FND08, FND10, FND12, FND13, FND19).** `configs/afd-v4-1.schema.json:22-23,96-115` define `convention` em `{total, partial_implicit_sink}` e associa `kind: afd_valid` a `total` e `kind: afd_partial` a `partial_implicit_sink`. `src/verificadores_v4/validator.py:71-86,215-244` exige todos os pares de `Q × Σ` sob `total` e apenas registra aviso de pares ausentes sob a convenção parcial. `src/verificadores_v4/model.py:92-120` totaliza um AFD parcial com sumidouro não final determinístico, sem mutar o documento; `src/verificadores_v4/model.py:126-137` simula ε com zero símbolos. `docs/decisoes_v4_fase1.md:15-16` registra explicitamente o sumidouro `q_poco` e a separação entre palavra vazia e transição ε. Esta proposta adota essa semântica e não inventa convenção diversa.

**Sem autoridade curricular externa.** Não há bibliografia ou validação matemática independente nestas fontes. Materiais e datasets antigos são apenas legado do projeto.

**Decisão de escopo — remoção de FND22.** O professor confirmou que o tópico "AFD e gramáticas regulares" não é necessário para a entrega. FND22 foi removido do catálogo por decisão de escopo, motivada pelo prazo curto do projeto. A exclusão representa priorização do projeto, não incorreção matemática do conteúdo. Nenhum átomo foi criado em substituição; FND23 e FND24 mantêm seus identificadores.

---

## 3. Critérios de seleção

Um conceito foi proposto como átomo quando:

1. é uma unidade conceitual identificável, não uma lista de exemplos;
2. possui evidência documental ou técnica nas fontes consultadas;
3. pode ser avaliado sem AFD concreto;
4. não exige estados, transições, tabelas, diagramas ou simulações;
5. não implementa indiretamente F03, F10, F11 ou F12;
6. é distinguível dos demais átomos por objetivo pedagógico e limites;
7. admite quatro formulações com operações cognitivas diferentes;
8. contribui para progressão pedagógica dos fundamentos de AFD.

Átomos excessivamente próximos foram separados por **limites explícitos**, não por renomeação artificial.

### 3.1 Fronteiras conceituais revisadas

| Par | Fronteira operacional |
|---|---|
| FND04 × FND05 × FND12 | FND04 define o mecanismo δ e seu domínio; FND05 define a propriedade de determinismo — destino único e proibição de ε; FND12 define a convenção de cobertura de `Q × Σ`. Um par sem destino é parcialidade (FND12), nunca não determinismo (FND05). |
| FND06 × FND09 | FND06 define q0 como origem única de toda computação, qualquer que seja a palavra. FND09 define ε como palavra de zero símbolos, cuja aceitação depende de q0 ∈ F. |
| FND07 × FND08 × FND11 | FND07 define F como conjunto de **estados** (possivelmente ∅ ou Q). FND08 define o predicado de aceitação δ*(q0, w) ∈ F, exigindo processamento definido até o final; transição ausente implica rejeição, não não determinismo. FND11 define L(M) como o **conjunto de palavras** aceitas. F e L(M) são objetos de tipos diferentes. |
| FND09 × FND10 | FND09 trata ε como palavra de comprimento zero. FND10 trata δ* como extensão recursiva de δ para palavras, com transição indefinida equivalendo a rejeição em AFD parcial. |
| FND12 × FND13 × FND19 | FND12 é a convenção `total`/`partial_implicit_sink` adotada na Fase 1. FND13 distingue sumidouro explícito, sumidouro implícito e totalização. FND19 adota a rejeição por transição indefinida como convenção para comparar estados em AFDs parciais. |
| FND14 × FND15 | FND14 trata alcançabilidade a partir de q0; FND15 trata produtividade — possibilidade de alcançar F — e a condição de infinitude por ciclo alcançável e produtivo. Um estado alcançável pode não ser produtivo. |
| FND17 × FND18 × FND19 | FND17 compara **linguagens** (L(M1) = L(M2)). FND18 compara **estruturas** por bijeção que preserva alfabeto, q0, F, transições definidas e transições ausentes. FND19 compara **estados** por indistinguibilidade, considerando todos os sufixos, para obter o AFD completo mínimo; a forma parcial pode manter o sumidouro implícito. Não é isomorfismo nem equivalência global de autômatos. |
| FND20 × FND21 | FND20 define a classe das linguagens regulares por reconhecimento por AFD. FND21 trata expressões regulares como formalismos descritivos equivalentes, sem ensinar operações booleanas como construção. |
| FND23 × FND24 | FND23 é condição necessária, não suficiente, de regularidade. FND24 distingue contagem modular/limitada, que AFDs reconhecem, de contador exato ilimitado, que não cabe em memória finita. |

Essas fronteiras orientam definições, objetivos, limites, relações e formulações Q1–Q4 de cada átomo.

---

## 4. Catálogo dos 23 átomos

### FND01 — Definição formal de AFD

- **Definição conceitual:** um AFD é uma quíntupla M = (Q, Σ, δ, q0, F).
- **Objetivo pedagógico:** reconhecer a estrutura formal básica do modelo.
- **Pré-requisito:** noção de conjunto finito e função.
- **Deve demonstrar:** nomear os cinco componentes e suas funções.
- **Limites:** não envolve simulação, construção de autômato ou exemplos concretos.
- **Relações:** base para FND02–FND08.
- **Fundamento:** `README.md:36`, `src/dataset_generator_v2.py:107-115`, `configs/afd-v4-1.schema.json:38-58`.
- **Risco de sobreposição:** alta com FND02–FND08 se a resposta detalhar componentes demais; limite: FND01 avalia apenas a quíntupla como todo.

### FND02 — Conjunto de estados Q

- **Definição conceitual:** Q é o conjunto finito não vazio de estados do AFD.
- **Objetivo pedagógico:** compreender o papel de Q e a exigência |Q| ≥ 1.
- **Pré-requisito:** FND01.
- **Deve demonstrar:** justificar por que Q não pode ser vazio e como q0 e F dependem dele.
- **Limites:** não pedir contagem de estados em um AFD específico.
- **Relações:** FND01, FND05, FND06, FND07.
- **Fundamento:** `configs/afd-v4-1.schema.json:38-43`, `src/verificadores_v4/validator.py:91-99`, `src/dataset_generator_v2.py:340-345`.
- **Risco:** médio com FND05 e FND06; limite: FND02 trata apenas Q, não q0 nem F.

### FND03 — Alfabeto Σ

- **Definição conceitual:** Σ é o conjunto finito de símbolos de entrada.
- **Objetivo pedagógico:** compreender que toda palavra processável é formada por símbolos de Σ.
- **Pré-requisito:** FND01.
- **Deve demonstrar:** explicar a relação entre Σ, palavras e domínio de δ.
- **Limites:** não enumerar símbolos de uma família específica.
- **Relações:** FND04, FND09, FND11.
- **Fundamento:** `configs/afd-v4-1.schema.json:44-48`, `src/verificadores_v4/validator.py:101-119`, `src/dataset_generator_v2.py:348-355`.
- **Risco:** médio com FND09; limite: FND03 foca Σ, FND09 foca ε.

### FND04 — Função de transição δ

- **Definição conceitual:** δ é o mecanismo que, quando definido para um par (q, a) ∈ Q × Σ, associa a ele um único destino em Q. δ pode ser **total**, definida para todo par de Q × Σ, ou **parcial**, com pares sem destino definido. A convenção adotada pelo projeto é tratada principalmente em FND12.
- **Objetivo pedagógico:** compreender δ como mecanismo de mudança de estado, sem confundir ausência de definição com não determinismo.
- **Pré-requisito:** FND02, FND03.
- **Deve demonstrar:** explicar o domínio, a unicidade de destino quando δ está definida e a distinção entre total e parcial em nível conceitual.
- **Limites:** não pedir tabela, grafo, δ(q,a) específico nem detalhar a convenção do projeto; não tratar par ausente como dois destinos.
- **Relações:** FND05 — determinismo como propriedade; FND12 — convenção total/parcial; FND10 — extensão δ*.
- **Fundamento:** `README.md:37-39`, `configs/afd-v4-1.schema.json:58-61`, `src/verificadores_v4/validator.py:168-213`, `src/dataset_generator_v2.py:107-115`.
- **Risco:** alto com FND05 e FND12; limite: FND04 é o mecanismo δ; FND05 é a propriedade de unicidade/ausência de ε; FND12 é a convenção de cobertura de Q × Σ.

### FND05 — Determinismo

- **Definição conceitual:** determinismo significa que um mesmo par (q, a) não possui dois destinos distintos e que o modelo AFD não admite transição ε. Um par sem destino é caso de parcialidade (FND12), não de não determinismo.
- **Objetivo pedagógico:** distinguir unicidade de destino e proibição de ε de outros aspectos da função de transição.
- **Pré-requisito:** FND04.
- **Deve demonstrar:** explicar por que dois destinos para o mesmo par violam o modelo e por que ausência de transição não é, por si, não determinismo.
- **Limites:** não analisar autômato concreto; não detalhar totalidade/parcialidade, que pertence a FND12.
- **Relações:** FND04 — mecanismo δ; FND12 — pares ausentes; FND09 — ε como palavra, não transição.
- **Fundamento:** `README.md:38`, `src/verificadores_v4/validator.py:194-204`, `src/dataset_generator_v2.py:117-128,478-485`.
- **Risco:** alto com FND04 e FND12; limite: FND05 avalia apenas unicidade de destino e proibição de transição ε.

### FND06 — Estado inicial q0

- **Definição conceitual:** q0 ∈ Q é o ponto de partida único de toda computação, independentemente da palavra processada. O modelo não impede que q0 também pertença a F: origem e estado final são papéis distintos que podem coexistir.
- **Objetivo pedagógico:** compreender unicidade, pertencimento a Q e papel de origem da computação, sem supor que q0 e F são conjuntos excludentes.
- **Pré-requisito:** FND02.
- **Deve demonstrar:** justificar por que q0 deve ser único e estar em Q, por que toda computação começa nele, inclusive quando a palavra é ε, e por que q0 ∈ F é permitido.
- **Limites:** não simular palavras a partir de q0 e não tratar aqui a condição de aceitação de ε, que pertence a FND09.
- **Relações:** FND01, FND02, FND07; FND09 — distinção entre origem e aceitação da palavra vazia.
- **Fundamento:** `configs/afd-v4-1.schema.json:49-52`, `src/verificadores_v4/validator.py:121-149`, `src/dataset_generator_v2.py:230-237`.
- **Risco:** médio com FND07; limite: FND06 foca q0; FND07 foca F e aceitação.

### FND07 — Estados finais F

- **Definição conceitual:** F ⊆ Q é o conjunto de estados finais (estados de aceitação). F é um conjunto de **estados**, não a linguagem reconhecida; pode ter vários elementos, ser vazia ou igual a Q.
- **Objetivo pedagógico:** compreender F como componente estrutural, distinguindo-o do predicado de aceitação e da linguagem reconhecida.
- **Pré-requisito:** FND02, FND06.
- **Deve demonstrar:** explicar que F pode ser ∅ ou Q e que pertencer a F não é o mesmo que pertencer a L(M).
- **Limites:** não testar palavra específica, não enumerar linguagens e não confundir estados finais com linguagens.
- **Relações:** FND06, FND08 — critério de aceitação; FND11 — linguagem reconhecida; FND16 — casos-limite.
- **Fundamento:** `configs/afd-v4-1.schema.json:53-57`, `src/verificadores_v4/validator.py:132-139,150-158`, `src/dataset_generator_v2.py:239-246`.
- **Risco:** alto com FND08 e FND16; limite: FND07 define F; FND08 define critério de aceitação; FND16 trata casos-limite ∅ e Σ*.

### FND08 — Critério de aceitação

- **Definição conceitual:** uma palavra w é aceita se, e somente se, o processamento de w está definido até o final e δ*(q0, w) ∈ F. Em AFD total, todo processamento de palavra sobre Σ está definido e o critério se reduz a δ*(q0, w) ∈ F. Em AFD parcial, se alguma transição necessária estiver indefinida, a palavra é rejeitada pela convenção de sumidouro implícito não final. Transição indefinida não é não determinismo.
- **Objetivo pedagógico:** compreender aceitação como predicado que combina processamento definido até o fim e pertencimento do estado final a F, nas convenções total e parcial.
- **Pré-requisito:** FND06, FND07, FND10, FND12.
- **Deve demonstrar:** enunciar o critério preservando δ*(q0, w) ∈ F; explicar que a aceitação exige processamento definido até o final; explicar que ausência de transição acarreta rejeição, não ambiguidade de destino.
- **Limites:** não apresentar percursos nem palavras específicas; não confundir transição indefinida com não determinismo; não detalhar a construção do sumidouro, que pertence a FND13.
- **Relações:** FND07 — conjunto F; FND10 — δ*; FND11 — linguagem resultante; FND12 — convenção parcial; FND13 — sumidouro implícito não final; FND05 — distinção em relação ao não determinismo.
- **Fundamento:** `README.md:41`, `src/dataset_generator_v2.py:130-137,239-246`, `src/verificadores_v4/model.py:126-165`, `docs/decisoes_v4_fase1.md:16`.
- **Risco:** alto com FND07, FND10 e FND11; limite: FND08 é o critério de aceitação, não a definição de F, de δ* nem da linguagem reconhecida.

### FND09 — Palavra vazia ε

- **Definição conceitual:** ε é a palavra de comprimento zero; não é uma transição.
- **Objetivo pedagógico:** separar palavra vazia de transição ε.
- **Pré-requisito:** FND03, FND06.
- **Deve demonstrar:** explicar que ε consome zero símbolos, que δ*(q0, ε) = q0 e que ε é aceita se e somente se q0 ∈ F.
- **Limites:** não simular cadeia concreta, não discutir AFND-ε em detalhe e não transformar ε em transição.
- **Relações:** FND03 — alfabeto; FND06 — origem, sem repetir aqui o papel de q0; FND10 — δ*; FND16 — caso-limite.
- **Fundamento:** `docs/decisoes_v4_fase1.md:16`, `src/dataset_generator_v2.py:146-152`.
- **Risco:** médio com FND03 e FND10; limite: FND09 trata ε como palavra, FND10 trata δ*.

### FND10 — Função de transição estendida δ*

- **Definição conceitual:** δ* estende δ de símbolos para palavras, com base δ*(q, ε) = q e passo recursivo sobre os símbolos da palavra. Em AFD total, δ*(q, w) é sempre um estado. Em AFD parcial, o processamento pode ficar indefinido se alguma transição necessária não existir; esse processamento é considerado rejeitado pela convenção de sumidouro implícito não final. A representação parcial não precisa produzir um estado explícito para toda palavra.
- **Objetivo pedagógico:** distinguir a extensão recursiva δ* da palavra vazia ε, da transição indefinida e da rejeição.
- **Pré-requisito:** FND04, FND09, FND12.
- **Deve demonstrar:** explicar a base ε e o passo recursivo de δ*; explicar que, em representação parcial, uma transição ausente interrompe o processamento e equivale à rejeição por sumidouro implícito, sem exigir estado explícito.
- **Limites:** não calcular δ* para palavra específica; não afirmar que δ* produz estado explícito para toda palavra em representação parcial; não detalhar o critério de aceitação (FND08), a convenção (FND12) nem a construção do sumidouro (FND13).
- **Relações:** FND04 — δ local; FND09 — ε como palavra e base recursiva; FND08 — critério de aceitação; FND12 — convenção parcial; FND13 — sumidouro implícito; FND11 — L(M).
- **Fundamento:** `src/dataset_generator_v2.py:130-137,154-161`, `src/verificadores_v4/model.py:92-120,126-165`, `docs/decisoes_v4_fase1.md:16`.
- **Risco:** alto com FND09; médio com FND08, FND12 e FND13; limite: FND10 é a extensão recursiva, não a palavra vazia, a convenção nem o critério de aceitação.

### FND11 — Linguagem reconhecida L(M)

- **Definição conceitual:** L(M) = {w ∈ Σ* | o processamento de w está definido até o final e δ*(q0, w) ∈ F}.
- **Objetivo pedagógico:** compreender que um AFD define um conjunto de palavras.
- **Pré-requisito:** FND03, FND08, FND10.
- **Deve demonstrar:** explicar a relação entre aceitação e pertencimento à linguagem.
- **Limites:** não listar palavras de uma família reservada.
- **Relações:** FND08, FND16, FND21.
- **Fundamento:** `src/dataset_generator_v2.py:130-137`, `README.md:37-41`.
- **Risco:** médio com FND08 e FND20; limite: FND11 é L(M); FND20 é a classe das linguagens regulares.

### FND12 — Totalidade e completude da transição

- **Definição conceitual:** δ é total quando todo par (q, a) ∈ Q × Σ possui destino; é parcial quando pelo menos um par não possui destino definido. A Fase 1 adota duas convenções: `total`, associada a `kind: afd_valid`, na qual pares ausentes são erro estrutural; e `partial_implicit_sink`, associada a `kind: afd_partial`, na qual pares ausentes são declarados e interpretados como rejeição por sumidouro implícito.
- **Objetivo pedagógico:** compreender a convenção de completude adotada pelo projeto, sem confundir ausência de transição com não determinismo.
- **Pré-requisito:** FND04, FND05.
- **Deve demonstrar:** distinguir as duas convenções implementadas e explicar que, sob `partial_implicit_sink`, a ausência é tratada como rejeição persistente, não como ambiguidade de destino.
- **Limites:** não perguntar quantidade de transições de AFD concreto; não detalhar a construção do sumidouro explícito, que pertence a FND13.
- **Relações:** FND04 — mecanismo δ e domínio; FND05 — determinismo; FND13 — sumidouro implícito e totalização.
- **Fundamento:** `configs/afd-v4-1.schema.json:22-23,96-115`, `src/verificadores_v4/validator.py:71-86,215-244`, `docs/decisoes_v4_fase1.md:15`, `src/dataset_generator_v2.py:163-169`.
- **Risco:** alto com FND04 e FND13; limite: FND12 é a convenção; FND13 é o mecanismo do estado sumidouro.

### FND13 — Estado sumidouro

- **Definição conceitual:** o projeto adota como acepção principal o **estado sumidouro não final**: s ∉ F e, para todo a ∈ Σ, δ(s, a) = s. Ele representa rejeição persistente. Distinguem-se três situações: (i) **sumidouro explícito**, estado presente em Q com essas propriedades; (ii) **sumidouro implícito**, da convenção `partial_implicit_sink`, em que pares ausentes não são listados e equivalem a rejeição; (iii) **totalização**, operação que redireciona pares ausentes para um sumidouro explícito — na Fase 1, `AFDCanonico.normalizar()` cria um sumidouro determinístico não final (`q_poco`, `q_poco_1`, ...). Absorvente em sentido geral é qualquer estado com δ(s, a) = s; nem todo absorvente é sumidouro de rejeição, pois a propriedade depende de s ∉ F.
- **Objetivo pedagógico:** compreender a rejeição persistente e distinguir sumidouro explícito, sumidouro implícito e totalização, sem supor que todo AFD possui um sumidouro explícito.
- **Pré-requisito:** FND12, FND07.
- **Deve demonstrar:** enunciar s ∉ F e δ(s, a) = s para todo a ∈ Σ; explicar o papel do sumidouro implícito na convenção parcial; explicar que a totalização introduz um estado explícito; e diferenciar sumidouro de estado inalcançável, que simplesmente não é alcançável a partir de q0.
- **Limites:** não nomear estados concretos, não desenhar autômato, não afirmar que todo AFD exige sumidouro explícito e não confundir absorvente com sumidouro de rejeição.
- **Relações:** FND12 — convenção `partial_implicit_sink`; FND14 — contraste com inalcançabilidade; FND15 — sumidouro não final não é produtivo; FND19 — mesmo sumidouro implícito na comparação de estados.
- **Fundamento:** `src/verificadores_v4/validator.py:215-244`, `src/verificadores_v4/model.py:92-120`, `docs/decisoes_v4_fase1.md:15`, `src/dataset_generator_v2.py:163-169,264-272`.
- **Risco:** médio com FND12, FND14, FND15 e FND19; limite: FND13 foca o mecanismo de rejeição persistente, não a convenção, a alcançabilidade nem a indistinguibilidade de estados.

### FND14 — Estados acessíveis e inalcançáveis

- **Definição conceitual:** q é acessível se existe alguma palavra que leva de q0 a q. Em contraste, q é produtivo se existe algum caminho de q até um estado em F. Produtividade pertence ao núcleo de FND15 e é evocada aqui apenas como distinção.
- **Objetivo pedagógico:** compreender que estados inalcançáveis não participam da linguagem e que acessibilidade não implica produtividade.
- **Pré-requisito:** FND06, FND10.
- **Deve demonstrar:** definir acessibilidade, justificar que remover estados inalcançáveis não altera L(M) e reconhecer que um estado alcançável pode não ser produtivo.
- **Limites:** não pedir cálculo em um AFD específico; não tratar a alcançabilidade como garantia de aceitação; não desenvolver aqui a condição de infinitude.
- **Relações:** FND06 — origem da alcançabilidade; FND15 — produtividade como propriedade distinta; FND19 — remoção prévia de inalcançáveis na minimização.
- **Fundamento:** `README.md:40`, `src/dataset_generator_v2.py:171-179`, `src/verificadores_v4/model.py` (`alcance_original`).
- **Risco:** médio com FND15 e FND20; limite: FND14 trata apenas se um estado pode ser alcançado a partir de q0; FND15 trata se dele é possível alcançar F.

### FND15 — Estados produtivos e linguagem infinita

- **Definição conceitual:** um estado é produtivo quando existe algum caminho dele até um estado final. A linguagem reconhecida por um AFD é infinita se, e somente se, existe um ciclo no grafo de transições que seja alcançável a partir do estado inicial e a partir do qual seja possível alcançar um estado final. Cada volta no ciclo consome pelo menos um símbolo, de modo que repetições diferentes do ciclo produzem palavras distintas.
- **Objetivo pedagógico:** relacionar produtividade, alcançabilidade, ciclos e infinitude sem executar um autômato.
- **Pré-requisito:** FND14, FND11.
- **Deve demonstrar:** enunciar a condição necessária e suficiente de infinitude com as duas restrições — ciclo alcançável a partir de q0 e ciclo do qual se alcança F — e explicar por que ciclos em componentes inalcançáveis ou não produtivos, como o de um sumidouro não final, não tornam L(M) infinita.
- **Limites:** não analisar grafo concreto, não enumerar palavras e não ensinar construção de linguagens por repetição exata de bloco.
- **Relações:** FND13 — estado morto como contraste; FND14 — alcançabilidade como pré-condição; FND19 — remoção de estados inúteis na minimização; FND24 — consequência teórica da memória finita.
- **Fundamento:** `src/dataset_generator_v2.py:181-186,274-281`. Condição matemática padrão para infinitude em grafos de AFD; não há referência bibliográfica externa no repositório.
- **Risco:** alto com FND11, FND14, FND20 e com a família reservada F11; limite: FND15 estabelece uma propriedade geral, não uma construção do tipo `(u)*`.

### FND16 — Casos-limite ∅ e Σ*

- **Definição conceitual:** ∅ é a linguagem que não contém palavra alguma; Σ* é a linguagem de todas as palavras sobre Σ. Ambas são **linguagens** — conjuntos de palavras —, não conjuntos de estados e não estados finais.
- **Objetivo pedagógico:** compreender os extremos da linguagem reconhecida sem confundi-los com componentes estruturais do AFD.
- **Pré-requisito:** FND03, FND07, FND11.
- **Deve demonstrar:** caracterizar ∅ e Σ* por suas definições e distinguir, por exemplo, F = ∅ (conjunto de estados vazio) de L(M) = ∅ (nenhuma palavra aceita); na convenção total, F = Q implica L(M) = Σ*.
- **Limites:** não descrever estados ou transições de autômatos específicos e não tratar ∅ ou Σ* como estados.
- **Relações:** FND07, FND11, FND21.
- **Fundamento:** `src/dataset_generator_v2.py:139-145,416-422`, `README.md:40`.
- **Risco:** alto com FND07 e F01; limite: FND16 trata extremos como linguagens, não conjuntos de estados nem o construtor F01.

### FND17 — Equivalência de linguagens reconhecidas

- **Definição conceitual:** M1 e M2 são equivalentes se L(M1) = L(M2).
- **Objetivo pedagógico:** distinguir equivalência semântica de igualdade estrutural.
- **Pré-requisito:** FND11.
- **Deve demonstrar:** definir equivalência por linguagens iguais.
- **Limites:** não comparar dois AFDs concretos nem executar produto.
- **Relações:** FND18, FND20.
- **Fundamento:** `src/dataset_generator_v2.py:198-204`, `docs/decisoes_v4_fase1.md:20`.
- **Risco:** alto com FND18 e FND20; limite: FND17 é igualdade de linguagens, FND18 é isomorfismo estrutural.

### FND18 — Isomorfismo entre AFDs

- **Definição conceitual:** para AFDs sobre o mesmo alfabeto Σ — totais ou parciais —, são isomorfos quando existe uma bijeção φ : Q1 → Q2 tal que: (1) φ(q0¹) = q0²; (2) q ∈ F1 se e somente se φ(q) ∈ F2; e (3) para todo q ∈ Q1 e a ∈ Σ, δ1(q, a) está definida se e somente se δ2(φ(q), a) está definida e, quando definidas, φ(δ1(q, a)) = δ2(φ(q), a). A condição (3) preserva tanto as transições definidas quanto a **ausência** de transições.
- **Objetivo pedagógico:** compreender igualdade estrutural por renomeação de estados, incluindo AFDs parciais, e distingui-la de equivalência de linguagens.
- **Pré-requisito:** FND02, FND12, FND17.
- **Deve demonstrar:** enunciar a bijeção e as condições de preservação de alfabeto, estado inicial, F, transições definidas e transições ausentes; explicar que isomorfismo implica equivalência de linguagens, mas equivalência de linguagens não implica isomorfismo.
- **Limites:** não fornecer pares concretos de AFD, não executar verificação, não confundir preservação de ausência com exigência de totalidade e não exigir o formato da tarefa EQ.
- **Relações:** FND17 — igualdade de linguagens; FND12 — AFDs parciais; FND19 — unicidade do mínimo a menos de isomorfismo; T4 — renomeação estrutural.
- **Fundamento:** `src/dataset_generator_v2.py:468-475`, `src/geradores_v4/transforms.py:202-237`. Observação pendente de confirmação: a extensão da definição a AFDs parciais preserva a ausência de transições e, por isso, estende-se às totalizações com sumidouro implícito da Fase 1.
- **Risco:** alto com FND17; limite: FND18 é igualdade estrutural, FND17 é igualdade da linguagem reconhecida.

### FND19 — Minimização e estados equivalentes

- **Definição conceitual:** dois estados p e q são indistinguíveis quando, para toda palavra z ∈ Σ* usada como sufixo, o processamento a partir de p e o processamento a partir de q produzem o mesmo resultado de aceitação. A comparação considera **todos os sufixos** e interpreta transição indefinida como **rejeição**, equivalente ao sumidouro implícito não final da convenção parcial adotada pelo projeto. A minimização agrupa as classes de equivalência e produz um **AFD completo equivalente com o menor número de estados, único a menos de isomorfismo**. Na representação parcial adotada pelo projeto, o sumidouro não final pode permanecer implícito, desde que a semântica de rejeição seja preservada. Estados inalcançáveis são removidos antes da comparação.
- **Objetivo pedagógico:** distinguir a forma completa da representação parcial, compreender que nomes diferentes não implicam estados semanticamente distintos e que as classes de indistinguibilidade fundam a minimização com semântica de rejeição preservada.
- **Pré-requisito:** FND12, FND13, FND14, FND17.
- **Deve demonstrar:** definir indistinguibilidade por todo sufixo; interpretar transição indefinida como rejeição; relacionar classes à minimização; justificar a remoção prévia de inalcançáveis; afirmar que o AFD completo mínimo é único a menos de isomorfismo e que a forma parcial pode manter o sumidouro implícito sem alterar a semântica.
- **Limites:** não executar particionamento, não gerar AFD concreto, não confundir fusão de estados com renomeação, não misturar equivalência de estados com isomorfismo entre autômatos e não afirmar unicidade irrestrita para codificações parciais brutas sem fixar a convenção.
- **Unicidade e convenção:** a afirmação de unicidade refere-se ao **AFD completo mínimo**, único a menos de isomorfismo. Codificações parciais brutas podem omitir o sumidouro de maneiras diferentes; por isso, a unicidade não vale para essas codificações sem fixar a convenção. Ela vale quando se adota a semântica de sumidouro implícito não final — ou, de modo equivalente, quando se compara a forma totalizada/normalizada —, preservando a rejeição.
- **Relações:** FND12 — convenção parcial; FND13 — sumidouro implícito; FND14 — inalcançáveis removidos antes da minimização; FND17 — linguagem preservada; FND18 — unicidade a menos de isomorfismo; T3 — duplicação de estado equivalente como contraste.
- **Fundamento:** `src/dataset_generator_v2.py:188-196,332-338`, `src/geradores_v4/transforms.py:124-199`, `src/verificadores_v4/model.py:92-120`, `docs/decisoes_v4_fase1.md:15`.
- **Risco:** alto com FND12/FND13/FND17/FND18 e T3; limite: FND19 trata indistinguibilidade de estados e minimização, não equivalência global de AFDs nem simples renomeação.

### FND20 — Linguagem regular

- **Definição conceitual:** L é regular se existe AFD que a reconhece.
- **Objetivo pedagógico:** situar AFDs dentro da classe das linguagens regulares.
- **Pré-requisito:** FND11.
- **Deve demonstrar:** caracterizar regularidade por reconhecimento por AFD.
- **Limites:** não listar linguagens de famílias reservadas.
- **Relações:** FND11, FND21, FND23, FND24.
- **Fundamento:** `src/dataset_generator_v2.py:206-217`, `docs/especificacao_v4_fase3.md:25-39`.
- **Risco:** alto com FND21, FND23 e FND24; limite: FND20 define a classe; os demais tratam modelos equivalentes e limites.

### FND21 — AFD e expressões regulares

- **Definição conceitual:** pelo Teorema de Kleene, expressões regulares e AFDs descrevem exatamente a mesma classe de linguagens: as linguagens regulares.
- **Objetivo pedagógico:** compreender a equivalência descritiva entre um formalismo algébrico (ER) e um modelo de reconhecimento (AFD).
- **Pré-requisito:** FND20.
- **Deve demonstrar:** afirmar a equivalência de classes, sem converter expressões específicas e sem usar união, interseção ou complemento como mecanismos de construção.
- **Limites:** não converter ER em AFD, não converter AFD em ER e não implementar indiretamente operações booleanas de construção ou a família reservada F12.
- **Relações:** FND20 — classe comum; FND23 — limite teórico das linguagens regulares.
- **Fundamento:** `src/dataset_generator_v2.py:206-217,302-313`.
- **Risco:** alto com FND20 e com F12; limite: FND21 trata apenas da equivalência entre formalismos, não de operações de combinação nem de construção.

### FND23 — Lema do bombeamento

- **Definição conceitual:** para toda linguagem regular L, existe um comprimento de bombeamento p ≥ 1 tal que, para toda palavra w ∈ L com |w| ≥ p, existe uma decomposição w = xyz que satisfaz |xy| ≤ p, |y| ≥ 1 e xyⁱz ∈ L para todo i ≥ 0.
- **Objetivo pedagógico:** compreender o lema como condição **necessária**, não suficiente, de regularidade, usada para provar não regularidade por contradição.
- **Pré-requisito:** FND20.
- **Deve demonstrar:** enunciar a ordem dos quantificadores — ∃p ≥ 1, ∀w ∈ L com |w| ≥ p, ∃xyz, ∀i ≥ 0 —, as duas desigualdades e a validade de xyⁱz ∈ L; explicar explicitamente que satisfazer o lema não prova que L é regular.
- **Limites:** não aplicar o lema a exemplos concretos que reproduzam famílias reservadas; não afirmar que o lema é suficiente.
- **Relações:** FND20 — classe regular; FND24 — interpretação sobre memória finita.
- **Fundamento:** `src/dataset_generator_v2.py:206-217,219-228`. Enunciado matemático padrão; o repositório não contém referência bibliográfica externa independente.
- **Risco:** alto com FND24 e F11; limite: FND23 enuncia uma condição necessária de regularidade, FND24 interpreta a limitação de memória.

### FND24 — Limite de memória dos AFDs

- **Definição conceitual:** a única informação que um AFD retém durante o processamento é o estado atual; como Q é finito, sua memória é finita. AFDs reconhecem propriedades envolvendo contagens limitadas e propriedades de contagem modular, como congruência módulo um inteiro fixo. O que um AFD não consegue é armazenar e distinguir arbitrariamente muitos valores de um contador exato ilimitado.
- **Objetivo pedagógico:** distinguir limites reais da memória finita de capacidades de contagem que o AFD possui efetivamente, evitando a generalização de que AFDs não conseguem contar.
- **Pré-requisito:** FND20, FND02.
- **Deve demonstrar:** justificar que contagem modular e limitada é reconhecível com número finito de estados, enquanto um contador exato com valores arbitrariamente grandes exigiria infinitos estados.
- **Limites:** não mencionar AP, pilha, máquina de Turing ou hierarquia de Chomsky; não usar linguagens de comprimento limitado ou outras famílias reservadas; não afirmar que AFDs não conseguem contar nada.
- **Relações:** FND15 — ciclos e infinitude; FND20 — classe regular; FND23 — lema como ferramenta de prova.
- **Fundamento:** `src/dataset_generator_v2.py:449-466`.
- **Risco:** alto com FND23; limite: FND23 é ferramenta de prova, FND24 é interpretação conceitual sobre memória finita.

---

## 5. Quatro formulações planejadas por átomo

As quatro formulações preservam os formatos Q1–Q4, mas não são paráfrases: Q1 produz uma definição; Q2 julga afirmações; Q3 discrimina conceitos próximos com justificativa curta; Q4 infere consequências teóricas. Q2 e Q4 foram revisados para não repetir Q1 nem Q3: Q2 trabalha com afirmações prontas fornecidas; Q4 sempre acrescenta uma implicação não declarada na definição.

### 5.1 Critérios por formação

| Formação | Conhecimento avaliado | Operação cognitiva | Como difere das outras três | Critério mínimo de resposta correta | Como evita AFD concreto |
|---|---|---|---|---|---|
| Q1 | Núcleo definicional do átomo | Recuperação e produção | Parte sem material de escolha ou contraste fornecido; não julga nem discrimina | Inclui os elementos essenciais e não acrescenta condição falsa | Pede apenas definição teórica |
| Q2 | Correção de afirmações sobre o núcleo | Julgamento justificado | Recebe afirmações prontas; exige classificação e justificativa, sem produzir a definição | Classifica corretamente e justifica pela definição | Afirmações são verbais e gerais |
| Q3 | Discriminação entre conceitos próximos | Identificação contrastiva com justificativa curta | Apresenta uma situação conceitual contrastiva e pede o conceito correspondente **e por que não é o conceito confundido**; não é reconhecimento superficial nem reprodução de Q1 | Escolhe o conceito correto e aponta a característica que o separa do conceito confundido | Contrastes são descrições conceituais, sem AFD nomeado, transição concreta ou validação |
| Q4 | Implicações da definição | Inferência e explicação | Parte de uma premissa teórica e deduce consequência nova; não julga lista nem repete definição | Consequência é compatível com a definição e não inventa premissa | Pede consequência teórica, não execução |

### 5.2 Formulações por átomo

A combinação das tabelas 5.1 e 5.2 registra, para cada átomo, o conhecimento avaliado, a operação cognitiva, a diferença entre formulações, o critério mínimo e a ausência de AFD concreto. Nenhuma célula é uma tarefa final. Q3 é sempre formulada como contraste conceitual entre o átomo e um vizinho confundível, com justificativa curta; grupos com risco especial recebem contrastes explícitos.

| Átomo | Q1 — produzir | Q2 — julgar | Q3 — discriminar com justificativa curta | Q4 — inferir | Critério específico do átomo |
|---|---|---|---|---|---|
| FND01 | Produzir a definição da quíntupla M = (Q, Σ, δ, q0, F) | Julgar afirmações sobre os cinco componentes | Contrastar a quíntupla com descrição que traz apenas alfabeto e regras; justificar o que falta | Inferir por que nenhum dos cinco componentes pode ser omitido | Cinco componentes nomeados; sem AFD concreto |
| FND02 | Produzir a definição de Q | Julgar afirmações prontas sobre a exigência de Q não vazio e finito | Distinguir descrição de Q de descrições de Σ e de F; justificar por que Q é finito e não vazio | Inferir dependência de q0 e F em relação a Q | Q finito e não vazio |
| FND03 | Produzir a definição de Σ | Julgar afirmações sobre palavras e símbolos fora de Σ | Distinguir Σ de Σ* e de Q em descrições; justificar por que símbolo fora de Σ não é entrada válida | Inferir por que a entrada deve usar símbolos de Σ | Σ como alfabeto; sem símbolos concretos |
| FND04 | Produzir a definição de δ, total e parcial, e seu domínio `Q × Σ` | Julgar afirmações prontas sobre destino único, par ausente e não determinismo | Distinguir δ de determinismo e de totalidade; justificar qual conceito explica um par sem destino | Inferir o que significa um par fora do domínio de δ | Domínio `Q × Σ`; destino único quando definido; ausência não é não determinismo |
| FND05 | Produzir a definição de determinismo | Julgar afirmações sobre dois destinos e sobre transição ε | Distinguir “dois destinos para o mesmo par” de “par sem destino”; justificar por que só o primeiro fere o determinismo | Inferir por que o modelo AFD exige unicidade de destino | Unicidade e proibição de ε; ausência não é não determinismo |
| FND06 | Produzir a definição de q0 | Julgar afirmações sobre unicidade, Q0 ⊆ Q e q0 ∈ F | Distinguir o papel de q0 como origem da condição q0 ∈ F; justificar que origem e pertença a F podem coexistir e que a origem é única | Inferir por que processar palavras diferentes no mesmo AFD pode produzir percursos distintos, embora todas as computações tenham a mesma origem; justificar a diferença entre estado inicial e percurso de processamento | q0 único e em Q; origem e F não são papéis excludentes |
| FND07 | Produzir a definição de F, incluindo F = ∅ e F = Q | Julgar afirmações sobre F ⊆ Q, F = ∅ e F = Q | Distinguir F (conjunto de estados) de L(M) (conjunto de palavras); justificar por que F = ∅ não é Σ* | Inferir por que F ⊆ Q impede que estado fora de Q seja de aceitação | F como conjunto de estados, não como linguagem |
| FND08 | Produzir o critério δ*(q0, w) ∈ F com processamento definido até o fim, incluindo a convenção parcial | Julgar afirmações sobre estado final, processamento definido e transição ausente | Distinguir “o estado pertence a F” de “a palavra é aceita”; justificar por que o critério envolve δ* e processamento definido | Inferir por que processamento indefinido em AFD parcial acarreta rejeição sem ser não determinismo | δ*(q0,w) ∈ F e processamento definido; sem palavra concreta |
| FND09 | Produzir a definição de ε como palavra sem símbolos | Julgar afirmações prontas sobre ε como palavra e sobre transição ε | Distinguir ε (palavra) de transição ε; justificar por que a palavra vazia consome zero símbolos | Inferir que a aceitação de ε é determinada por q0 ∈ F | ε como palavra de comprimento zero |
| FND10 | Produzir a definição recursiva de δ* com base ε e passo sobre símbolos | Julgar afirmações sobre δ*(q, ε) e sobre processamento indefinido em AFD parcial | Distinguir δ* de ε, de transição indefinida e de rejeição; justificar por que a base não é transição e por que ausência não produz estado explícito | Inferir por que δ* depende de δ e da convenção parcial para processar palavras | Base ε e passo recursivo; ausência equivale a rejeição implícita; sem cálculo concreto |
| FND11 | Produzir a definição de L(M) | Julgar afirmações sobre L(M) como conjunto, não sobre aceitação individual | Distinguir L(M) do critério de aceitação de uma palavra; justificar por que é conjunto de palavras | Inferir que uma palavra pertence a L(M) pela aceitação, não pelo nome do estado final; justificar por que palavras aceitas em estados finais distintos pertencem à mesma linguagem | Conjunto definido por δ* e F |
| FND12 | Produzir a distinção entre as convenções `total` e `partial_implicit_sink` | Julgar afirmações sobre pares ausentes sob cada convenção | Distinguir `total` de `partial_implicit_sink`; justificar por que par ausente não é não determinismo | Inferir consequência geral da convenção parcial para a rejeição | Convenção implementada; sem construção do sumidouro |
| FND13 | Produzir a definição de sumidouro não final | Julgar afirmações sobre s ∉ F, δ(s,a)=s e sumidouro implícito | Distinguir sumidouro explícito, implícito e estado inalcançável; justificar que os dois primeiros podem representar rejeição persistente, enquanto inalcançabilidade é apenas ausência de caminho desde q0 e não define sumidouro | Inferir por que um sumidouro não final não é produtivo | Não final e auto-transições em ambas as formas; inalcançável ≠ sumidouro |
| FND14 | Produzir a definição de acessibilidade | Julgar afirmações sobre inalcançáveis e sua remoção | Distinguir acessibilidade de produtividade; justificar por que estado alcançável pode não ser produtivo | Inferir por que remover inalcançáveis não altera L(M) | A partir de q0; sem cálculo concreto |
| FND15 | Produzir a condição necessária e suficiente de infinitude | Julgar afirmações sobre ciclos em componentes inalcançáveis ou não produtivos | Distinguir ciclo alcançável/produtivo de ciclo morto; justificar qual gera infinitude | Inferir por que cada volta consome ao menos um símbolo | Ciclo alcançável e produtivo; sem `(u)*` |
| FND16 | Produzir as definições de ∅ e Σ* como linguagens | Julgar afirmações sobre extremos e sobre F = ∅ | Distinguir ∅ e Σ* de estados e conjuntos de estados; justificar a distinção | Inferir por que L(M) = ∅ não implica Q = ∅ | Sem estados ou transições |
| FND17 | Produzir a definição de equivalência por L(M1) = L(M2) | Julgar afirmações sobre igualdade de linguagens | Distinguir equivalência de isomorfismo e de minimização; justificar qual noção compara L(M1) e L(M2) | Inferir por que estruturas diferentes podem ser equivalentes | Igualdade de linguagem; sem comparação de AFDs |
| FND18 | Produzir a definição de isomorfismo incluindo AFDs parciais | Julgar afirmações sobre bijeção, preservação e transições ausentes | Distinguir isomorfismo de equivalência; justificar por que equivalência não implica isomorfismo | Inferir que isomorfismo implica equivalência, não o contrário | Mesmo alfabeto; preservação de definidas e ausentes |
| FND19 | Produzir definição de indistinguibilidade por todo sufixo, com transição indefinida como rejeição | Julgar afirmações sobre sufixos, nomes diferentes e preservação da semântica de rejeição | Distinguir fusão de estados indistinguíveis de renomeação e de equivalência de AFDs; justificar a diferença | Inferir por que o mínimo completo é único a menos de isomorfismo e por que a forma parcial pode manter o sumidouro implícito | Todo sufixo; mínimo completo único salvo isomorfismo; parcial com semântica preservada |
| FND20 | Produzir definição de linguagem regular | Julgar afirmações sobre reconhecimento por AFD | Distinguir a classe das linguagens regulares de um AFD particular; justificar a equivalência definicional | Inferir por que a regularidade de L não depende da convenção `total` ou `partial_implicit_sink` | Sem listar linguagens reservadas |
| FND21 | Produzir definição da equivalência ER–AFD | Julgar afirmações sobre ER e AFD como formalismos | Distinguir equivalência descritiva de uso de operadores como construção; justificar ausência de operações booleanas | Inferir que, se uma linguagem é descrita por uma expressão regular, existe um AFD que a reconhece; justificar a passagem da descrição para o reconhecimento sem converter expressões | Sem conversão; sem operações booleanas |
| FND23 | Produzir enunciado do lema com p, xyz e i ≥ 0 | Julgar afirmações sobre condição necessária | Distinguir lema necessário de critério suficiente; justificar por que satisfazê-lo não prova regularidade | Inferir uso do lema para não regularidade | Quantificadores corretos; sem aplicação a linguagens concretas |
| FND24 | Produzir definição de memória finita e estado atual | Julgar afirmações sobre contagem modular e contador exato ilimitado | Distinguir contagem modular/limitada de contagem exata arbitrária; justificar o que AFD reconhece | Inferir por que contagem modular cabe em número finito de estados | Sem AP, pilha, MT ou famílias reservadas |

**[PROPOSTA PENDENTE]** Nenhuma das entradas acima é uma tarefa final. Rubricas, textos completos e respostas de referência ainda devem ser aprovados.

---

## 6. Análise de sobreposição

| Par | Risco | Distinção revisada e mitigação |
|---|---|---|
| FND01 × FND02–FND08 | Alto | FND01 trata apenas a quíntupla como todo; FND02–FND08 tratam componentes e critérios isolados |
| FND04 × FND05 × FND12 | Alto | FND04 = domínio e destino de δ; FND05 = unicidade e proibição de ε; FND12 = convenção `total`/`partial_implicit_sink`. Par ausente não é não determinismo |
| FND06 × FND07 | Médio | q0 é origem única de toda computação; F é conjunto de estados de aceitação |
| FND06 × FND09 | Alto | FND06 Q4 trata q0 como origem, qualquer que seja a palavra; FND09 Q4 trata ε como zero símbolos e aceitação por q0 ∈ F |
| FND07 × FND08 × FND11 | Alto | FND07 = conjunto de estados; FND08 = predicado δ*(q0,w) ∈ F; FND11 = conjunto de palavras aceitas |
| FND09 × FND10 | Alto | FND09 = palavra ε; FND10 = extensão recursiva δ* |
| FND12 × FND13 × FND19 | Alto | Convenção, mecanismo de rejeição persistente e comparação de estados são níveis distintos, mas compartilham o sumidouro implícito da Fase 1 |
| FND14 × FND15 | Alto | FND14 = alcançabilidade a partir de q0; FND15 = produtividade e ciclo alcançável/produtivo; alcance não garante aceitação |
| FND15 × FND20/FND24 | Médio | FND15 é propriedade interna do grafo; FND20 é a classe regular; FND24 é limite de memória |
| FND16 × F01 | Médio | FND16 define extremos como linguagens; F01 é família com construtor concreto |
| FND17 × FND18 × FND19 | Alto | FND17 compara linguagens; FND18 compara estruturas por bijeção; FND19 compara estados por indistinguibilidade para minimizar |
| FND20 × FND21 | Alto | FND20 define a classe por reconhecimento; FND21 ER como formalismo descritivo equivalente, sem operações de combinação |
| FND23 × FND24 | Alto | FND23 condição necessária de regularidade; FND24 distinção entre contagem modular e contador exato ilimitado |

**Não há correspondência artificial entre os 23 átomos e CC1–CC6.** CC1–CC6 são formatos de tarefa conceitual para famílias reservadas; FND01–FND21, FND23 e FND24 são conteúdos teóricos de fundamentos.

### 6.1 Auditoria anti-F03/F11/F12

| Família reservada | Risco | Tratamento adotado |
|---|---|---|
| F11 — repetição exata | FND15 poderia ensinar construção por repetição de bloco | FND15 enuncia apenas a condição geral de infinitude por ciclo alcançável e produtivo. Não apresenta `(u)*`, não pede construção e não usa linguagens de bloco concreto |
| F12 — combinações booleanas | FND21 poderia introduzir união, interseção, complemento ou concatenação como mecanismo de construção | FND21 limita-se à equivalência entre ER e AFD como classes descritivas. Não usa operadores como mecanismo de construção e não implementa composição booleana |
| F03 — comprimento limitado | FND24 poderia depender de linguagens de comprimento limitado | FND24 trata memória finita em termos gerais: distingue contagem exata ilimitada de propriedades limitadas/modulares sem usar famílias concretas |

Resultado: nenhum átomo foi formulado como construtor, instância ou exemplo das famílias reservadas. FND15, FND21 e FND24 permanecem conceituais e gerais.

---

## 7. Proposta de distribuição por split

**[PROPOSTA PENDENTE DE APROVAÇÃO]**

| Split | Átomos | IDs | Formulações por átomo | Tarefas |
|---|---:|---|---:|---:|
| train | 12 | FND01–FND12 | 4 | 48 |
| validation | 4 | FND13–FND16 | 4 | 16 |
| test_structural | 4 | FND17–FND20 | 4 | 16 |
| test_conceptual | 3 | FND21, FND23–FND24 | 4 | 12 |
| **Total** | **23** | **FND01–FND21, FND23–FND24** | **4** | **92** |

Regra recomendada: **todas as quatro formulações de um mesmo átomo permanecem no mesmo split**.

Essa regra reduz o vazamento direto entre formulações do mesmo fundamento, mas **não elimina toda sobreposição semântica entre fundamentos relacionados** — por exemplo, FND17/FND18 e FND20/FND21. A auditoria semântica entre átomos continua necessária.

Vantagens:

1. evita que o mesmo núcleo conceitual apareça em treino e teste;
2. reduz vazamento semântico;
3. preserva a distribuição revisada 48/16/16/12;
4. simplifica auditoria por `fundamento_id`;
5. permite progressão: definições básicas em train, propriedades estruturais em validation, equivalência/minimização em test_structural, teoria de linguagens regulares em test_conceptual.

Limitações:

1. ainda pode haver sobreposição conceitual entre átomos em splits diferentes;
2. pares como FND17/FND18 e FND20/FND21 exigem auditoria semântica;
3. a distribuição agrupa conceitos por dificuldade, não por cobertura aleatória; isso é intencional, mas precisa de aprovação;
4. se o responsável exigir que pares correlatos fiquem juntos, a distribuição deve ser revisada antes da implementação.

A distribuição é compatível com a especificação da Fase 3, desde que aprovada.

---

## 8. Auditoria de cobertura

| Área | Átomos | Cobertura |
|---|---|---|
| Definição formal | FND01–FND08 | quíntupla, Q, Σ, δ, q0, F, aceitação, ε e δ* |
| Operação e linguagem | FND09–FND11 | ε, δ* e L(M) |
| Convenções e estrutura | FND12–FND15 | total/parcial, sumidouro, acessibilidade, produtividade/ciclos |
| Casos-limite | FND16 | ∅ e Σ* |
| Equivalência e minimização | FND17–FND19 | equivalência, isomorfismo, minimização |
| Teoria de linguagens regulares | FND20, FND21, FND23, FND24 | regularidade, ER, bombeamento, memória finita |

Cobertura avaliada:

- fundamentos essenciais de AFD: **cobertos**;
- redundância forçada: **não identificada**;
- independência conceitual: **razoável**, com pares de risco listados;
- progressão pedagógica: **presente**;
- possibilidade de quatro formulações: **presente**;
- critérios de avaliação: descritos em nível conceitual, pendentes de rubrica;
- dependência de AFD concreto: **ausente**;
- compatibilidade com Alternativa B: **sim**, sem construtores para reservadas;
- sobreposição indevida com CC1–CC6: **nenhuma correspondência forçada**;
- FND22 removido por decisão de escopo; sem pendência curricular sobre esse tópico.

---

## 9. Pendências e decisões que dependem de aprovação

| Item | Classificação |
|---|---|
| Aprovar os 23 IDs, nomes e definições revisados | Bloqueante |
| Confirmar as correções matemáticas de FND06, FND07, FND12, FND13, FND14, FND16, FND18, FND19, FND23 e FND24 | Bloqueante |
| Confirmar a extensão da definição de isomorfismo (FND18) a AFDs parciais com preservação de transições ausentes | Bloqueante |
| Confirmar a convenção de indistinguibilidade em FND19 — transição indefinida como rejeição por sumidouro implícito — e a unicidade do mínimo completo sob essa convenção | Bloqueante |
| Confirmar a semântica de aceitação e de δ* para AFDs parciais em FND08 e FND10 — processamento definido, rejeição por transição ausente e sumidouro implícito sem estado explícito obrigatório | Bloqueante |
| Aprovar a distribuição 12/4/4/3 por split | Bloqueante |
| Aprovar a regra de manter quatro formulações por átomo no mesmo split | Bloqueante |
| Aprovar as quatro operações cognitivas Q1–Q4, a distinção Q1 × Q3 e o formato contrastivo de Q3 | Bloqueante |
| Formalizar rubricas e respostas de referência das 92 tarefas | Bloqueante |
| Revisar pares de alta sobreposição, incluindo FND06 × FND09 e os trios FND04/05/12, FND07/08/11 e FND17/18/19 | Importante |
| Confirmar que FND15 e FND24 não aproximam famílias reservadas | Importante |
| Confirmar que FND21 não implementa F12 indiretamente | Importante |
| Confirmar se afirmações matemáticas padrão sem referência externa no repositório exigem validação formal adicional | Importante |
| Integrar `fundamento_id` ao manifesto futuro | Importante |

Fontes e limitações:

- **Nenhum átomo foi incluído sem fonte documental ou técnica identificada.**
- `docs/especificacao_v4_fase3.md` fornece autoridade apenas para quantitativos e decisões de divisão; não valida matematicamente os conceitos.
- `configs/afd-v4-1.schema.json` e `src/verificadores_v4/validator.py` são evidência de implementação da representação e das regras estruturais, não aprovação pedagógica.
- `src/dataset_generator_v2.py` é precedente pedagógico legado da V2/V3; a presença de um conceito lá não implica validação matemática independente nem aprovação V4.
- Átomos FND17–FND21, FND23–FND24 apoiam-se fortemente nesse precedente e não estão implementados como construtores V4; permanecem como proposta pendente.
- Afirmações matemáticas padrão — condição de infinitude em FND15, isomorfismo em FND18, indistinguibilidade em FND19, lema do bombeamento em FND23 e limite de memória em FND24 — não possuem referência bibliográfica externa no repositório; devem ser confirmadas se o responsável exigir validação formal adicional.
- FND22 foi removido por decisão de escopo do professor, motivada pelo prazo curto; a exclusão não indica incorreção matemática do conteúdo.
- FND15, FND21 e FND24 foram auditados contra F11, F12 e F03 e permanecem gerais, sem exemplos concretos dessas famílias.

---

## 10. Conclusão sobre a viabilidade do catálogo

O catálogo de 23 átomos é tecnicamente viável e documentalmente fundamentado. Os átomos cobrem a definição formal de AFD, seus componentes, convenções estruturais, propriedades gerais, equivalência, minimização e fundamentos de linguagens regulares sem exigir AFD concreto. FND22 foi removido por decisão de escopo do professor, motivada pelo prazo curto da entrega; a exclusão é priorização do projeto, não incorreção matemática do conteúdo.

A proposta é compatível com a Alternativa B, não atribui construtores a famílias reservadas e não cria correspondência artificial com CC1–CC6. As formulações Q1–Q4 foram revisadas para discriminar conceitos próximos sem exigir construção ou validação de AFDs concretos.

A inclusão no dataset depende de aprovação explícita do catálogo, da distribuição por split e das quatro operações de formulação. Nenhuma tarefa final foi gerada.

**PROPOSTA PENDENTE DE APROVAÇÃO — não autorizar implementação ainda.**
