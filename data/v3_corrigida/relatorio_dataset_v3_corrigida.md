# Relatório do Dataset V3 Corrigido — FormaisAutoQwen

## 1. Resumo Geral

| Métrica | Valor |
|---------|-------|
| Total de exemplos | 243 |
| Treino | 191 (78.6%) |
| Validação | 26 (10.7%) |
| Teste | 26 (10.7%) |
| Categorias distintas | 6 |
| Famílias canônicas (total) | 59 |

## 2. Distribuição por Categoria

| Categoria | Total | Train | Val | Test | % Total |
|-----------|-------|-------|-----|------|---------|
| analise_erros | 10 | 8 | 1 | 1 | 4.1% |
| construcao | 24 | 18 | 3 | 3 | 9.9% |
| fundamentos | 41 | 39 | 1 | 1 | 16.9% |
| interpretacao | 24 | 18 | 3 | 3 | 9.9% |
| simulacao | 96 | 72 | 12 | 12 | 39.5% |
| validacao | 48 | 36 | 6 | 6 | 19.8% |

> **Fundamentos:** 41 exemplos = **16.9%** do total
> Meta: 10–15%. ✓ ATINGIDA

## 3. Verificação de Vazamento de Nomes

**Vazamentos encontrados:** 0

> ✓ **Zero vazamentos de nomes internos nos prompts.**

## 4. Verificação de Sobreposição Estrutural (Isomorfismo)

| Par de splits | Famílias sobrepostas |
|--------------|----------------------|
| train ↔ val | 0 |
| train ↔ test | 0 |
| val ↔ test | 0 |

> ✓ **Zero sobreposições estruturais entre splits.**

## 5. Tipos de Erro em analise_erros

| Tipo de Erro | Presente |
|-------------|---------|
| NAO_DETERMINISMO | ✓ |
| AFD_INCOMPLETO | ✓ |
| ESTADO_INICIAL_FORA_DE_Q | ✓ |
| TRANSICAO_ORIGEM_INVALIDA | ✓ |
| TRANSICAO_DESTINO_INVALIDO | ✓ |
| SEM_ESTADOS_FINAIS | ✓ |
| ESTADOS_FINAIS_FORA_DE_Q | ✓ |

## 6. Métricas de Tamanho

### Comprimento em Caracteres (user + assistant)

| Percentil | Caracteres |
|-----------|-----------|
| p50 | 555 |
| p75 | 872 |
| p90 | 982 |
| p95 | 1037 |
| p99 | 1363 |

### Comprimento em Palavras (user + assistant)

| Percentil | Palavras |
|-----------|---------|
| p50 | 120 |
| p75 | 168 |
| p90 | 181 |
| p95 | 190 |
| p99 | 268 |

### Contagem Real de Tokens (tokenizer Qwen3-0.6B local)

> Tokenizer: `C:\Users\Pedro\OneDrive\Área de Trabalho\FormaisAutoQwen\FormaisAutoQwen_backup_copia_20261125_015719-20261125T020328Z-1-001\FormaisAutoQwen_backup_copia_20261125_015719\resultados\formaisautoqwen-lora\adaptador\tokenizer.json`

| Percentil | Tokens (total com overhead) |
|-----------|----------------------------|
| p50 | 357 |
| p75 | 440 |
| p90 | 481 |
| p95 | 502 |
| p99 | 629 |
| max | 751 |

> **Recomendação de max_length:** ≥ 1024
> Baseado no token máximo observado: 751 tokens.

## 7. Problemas de Schema

**Total de problemas:** 0

> ✓ **Zero problemas de schema.**

## 8. Recomendação Final

✅ **APROVADO PARA FINE-TUNING**

Dataset sem problemas críticos. Pode prosseguir para a etapa de treinamento.

---
*Relatório gerado automaticamente pelo pipeline FormaisAutoQwen V3 Corrigida*