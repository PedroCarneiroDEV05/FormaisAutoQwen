# Relatório de Geração e Validação do Dataset — FormaisAutoQwen V3

## 1. Resumo Quantitativo
- **Total bruto gerado:** 766
- **Duplicatas removidas:** 0
- **Total válido e único:** 766
- **Erros de validação simbólica/schema:** 0
- **Vazamentos detectados entre train/val/test:** 0
- **Sobreposições exatas do treino com benchmarks legados:** 0

## 2. Distribuição por Conjunto (Splits sem Vazamento)
| Conjunto | Quantidade | Percentual |
|---|---:|---:|
| `train` | 581 | 75.8% |
| `val` | 92 | 12.0% |
| `test` | 93 | 12.1% |

## 3. Distribuição por Categoria
| Categoria | Total | `train` | `val` | `test` |
|---|---:|---:|---:|---:|
| `analise_erros` | 174 | 132 | 21 | 21 |
| `construcao` | 116 | 88 | 14 | 14 |
| `fundamentos` | 12 | 9 | 1 | 2 |
| `interpretacao` | 116 | 88 | 14 | 14 |
| `simulacao` | 232 | 176 | 28 | 28 |
| `validacao` | 116 | 88 | 14 | 14 |

## 4. Diversidade Estrutural (Estados e Alfabetos)
### Quantidade de Estados
| Estados | Exemplos |
|---|---:|
| Conceitual (sem autômato fixo) | 8 |
| 2 estados | 238 |
| 3 estados | 260 |
| 4 estados | 143 |
| 5 estados | 117 |

### Alfabetos Utilizados
| Alfabeto Σ | Exemplos |
|---|---:|
| `(conceitual)` | 8 |
| `{0,1,2}` | 79 |
| `{0,1}` | 209 |
| `{a,b,c}` | 78 |
| `{a,b}` | 196 |
| `{x,y}` | 196 |

## 5. Erros e Inconsistências Encontrados
- **Novo dataset V3:** 0 erros de schema ou validação simbólica encontrados.
- **Isolamento de splits:** 0 vazamentos entre `train`, `val` e `test`.

### Auditoria do rascunho legado (`afd_v3.jsonl`, não incluído sem saneamento)
- Total de registros no arquivo legado: 30
- Problemas de schema identificados:
  - Usa chave 'mensagens' (português) em vez de 'messages' (padrão SFTTrainer).
- Colisões de conteúdo detectadas com arquivos de avaliação legados: **3**
  - Linha 21 (`avaliacao_afd_v3.jsonl`, Jaccard=0.52): "Qual é a diferença entre a função de transição δ e o conjunto de estados finais F?"
  - Linha 23 (`avaliacao_afd_v3.jsonl`, Jaccard=0.452): "Em um AFD para palavras binárias terminadas em 1, a palavra 1101 é aceita? Mostre cada transição."
  - Linha 25 (`avaliacao_afd_v3.jsonl`, Jaccard=0.63): "Um AFD tem Q={q0,q1}, alfabeto {a,b}, estado inicial q0, F={q1}, δ(q0,a)=q1 e δ(q1,b)=q0. A palavra ab é aceita?"
