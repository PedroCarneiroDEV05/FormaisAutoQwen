# Decisoes tecnicas — Fase 1 V4

## Escopo

Implementados nesta fase: envelope JSON `afd-v4-1`, representacao canonica, validacao estrutural, simulacao, busca S1/S2/S3, equivalencia exata e verificacao das pre-condicoes de T1/T2a/T2b/T3/T4. Nao ha gerador, splitter, treinamento ou inferencia nesta fase.

## Decisoes

1. **Arquivo JSON Schema** em `configs/afd-v4-1.schema.json` declara o padrao Draft 2020-12. O validador interno em `src/verificadores_v4/schema.py` implementa **apenas o subconjunto de keywords necessario ao schema atual** (`$ref`, `type`, `const`, `enum`, `required`, `properties`, `additionalProperties`, `items`, `minItems`, `maxItems`, `uniqueItems`, `minLength`, `minimum`, `oneOf`, `allOf`, `if`, `then`). Isso **nao** equivale a um validador generico e completo do padrao.
2. **Validacao independente do meta-schema nao executada:** o modulo `jsonschema` nao esta disponivel no ambiente e nao foi instalado. A compatibilidade do arquivo com Draft 2020-12 foi verificada apenas por leitura das keywords utilizadas.
3. **`minimum` implementado** conforme Draft 2020-12: valores abaixo do limite sao rejeitados; booleanos nao sao tratados como numeros; o caminho do erro e preservado.
4. **`integer` conforme Draft 2020-12:** numeros com parte fracionaria zero, inclusive `4.0` e `-2.0`, sao aceitos; `4.5`, `True` e `False` sao rejeitados; `number` continua distinto de `integer`.
5. **Separacao de camadas:** o schema valida forma; `validar_documento` valida consistencias de representacao; `validar_estrutura` verifica propriedades formais; `equivalence` decide equivalencia.
6. **`claimed_language`** e opcional e anulavel (`oneOf` objeto/`null`).
7. **Normalizacao nao muta o documento:** `AFDCanonico.normalizar()` retorna novo objeto com sumidouro deterministico `q_poco`, `q_poco_1`, ... e guarda `documento_original` e `normalizado_de`.
8. **ε nunca e transicao:** `epsilon_transitions` e campo separado e sempre sinalizado como erro estrutural. Palavra vazia e simulada por zero simbolos.
9. **Busca A** usa configuracoes `(estado, consumed)`, evitando o erro de descartar `q0` alcancavel por palavra nao vazia em `Σ*`.
10. **Busca B** enumera shortlex ate a cota `2 * |Q_normalizado| + 1`, com `n = |Q|`. Demonstracao validada: (Lema 1) a menor palavra nao vazia de uma classe tem comprimento `<= n`, pois um percurso com mais de `n` transicoes repete estado e a remocao do ciclo preserva o estado final e a nao-vacuidade. (Lema 2) a segunda menor palavra distinta tem comprimento `<= 2n`: se `|w2| > 2n`, remove-se um ciclo de comprimento `<= n` dos primeiros `n+1` estados de `w2`; a palavra reduzida permanece na classe, e e nao vazia, logo pela minimalidade de `w2` deve ser `w1`; assim `w2` e `w1` com ciclo inserido e `|w2| <= |w1|+n <= 2n`, contradicao. A prova vale para aceitacao e rejeicao, inclusive com `q0` na classe, e nao depende da ordem dos símbolos. A cota `2n+1` e segura; shortlex apenas escolhe qual palavra e chamada de "segunda".
11. **`coverage_limitation`** registra a classe nao vazia ausente na realizacao: `NO_NONEMPTY_ACCEPTING_WORD` ou `NO_NONEMPTY_REJECTING_WORD`.
12. **Equivalencia exata** por BFS no produto; retorna menor contraexemplo. Alfabetos diferentes exigem politica explicita (`exigir_iguais` ou `uniao`).
13. **T2a/T2b** sao distintas: T2a exige par ausente em estado alcancavel; T2b exige todos os pares ausentes em estados inalcancaveis e rejeita qualquer par alcancavel.
14. **Teste real de classe unitaria:** `test_classe_unitaria_real_sem_mock` usa o AFD total da linguagem `{b}` sobre `{a,b}` e chama as funcoes reais do simulador, sem mocks, verificando primeira palavra aceita `b`, ausencia de segunda palavra aceita dentro da cota, segunda palavra rejeitada `a`, metadados e terminacao.

## Limitacoes registradas

- O teste `test_fallback_defensivo_classe_unica` permanece como teste defensivo com mocks; nao substitui o teste real de classe unitaria.
- A validacao mecanica independente do meta-schema Draft 2020-12 continua pendente porque `jsonschema` nao esta instalado. Nenhuma certificacao externa de conformidade foi executada.
