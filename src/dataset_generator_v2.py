"""
dataset_generator_v2.py — Gerador de dataset V3 corrigido para FormaisAutoQwen.

Correções aplicadas:
  1. VAZAMENTO DE NOMES: prompts usam "Autômato M" em vez de AFD {nome_interno}
  2. FORMATO TUTOR (5 passos) em analise_erros
  3. NOVOS TIPOS DE ERRO: ESTADO_INICIAL_FORA_DE_Q, TRANSICAO_ORIGEM_INVALIDA,
     TRANSICAO_DESTINO_INVALIDO, SEM_ESTADOS_FINAIS
  4. CAMPO familia_canonica: chave de agrupamento independente do alfabeto
  5. DIVERSIDADE de nomes de estados entre famílias
  6. FUNDAMENTOS ampliados a ~15% do dataset
"""

from __future__ import annotations

import hashlib
import json
import random
from dataclasses import dataclass, field
from typing import List, Optional

from .afd_engine import AFD, validar_especificacao_afd
from .afd_models import EspecificacaoAFD, Transicao, ResultadoValidacao

# ---------------------------------------------------------------------------
# Tipos auxiliares
# ---------------------------------------------------------------------------

@dataclass
class ExemploDataset:
    categoria: str          # fundamentos | interpretacao | construcao | simulacao | analise_erros | validacao
    familia_canonica: str   # chave estrutural independente do alfabeto
    messages: List[dict]    # [{"role": "system"}, {"role": "user"}, {"role": "assistant"}]
    metadados: dict = field(default_factory=dict)

    def to_jsonl_dict(self) -> dict:
        return {
            "categoria": self.categoria,
            "familia_canonica": self.familia_canonica,
            "messages": self.messages,
            "metadados": self.metadados,
        }

# ---------------------------------------------------------------------------
# Prompt de sistema
# ---------------------------------------------------------------------------

SYSTEM_PROMPT = (
    "Você é um tutor especializado em Linguagens Formais e Autômatos. "
    "Explica conceitos de Autômatos Finitos Determinísticos (AFD) de forma didática, "
    "passo a passo, em português, adequado para estudantes universitários."
)

# ---------------------------------------------------------------------------
# Famílias de AFDs — organizadas por família canônica
# ---------------------------------------------------------------------------
# Cada família define a ESTRUTURA (independente do alfabeto).
# Variantes são geradas com alfabetos diferentes, sempre agrupadas juntas.

def _alpha_variants():
    """Retorna pares (nomes_simbolos, nomes_estados) para gerar variantes."""
    return [
        (["0", "1"],   ["q0", "q1", "q2", "q3"]),
        (["a", "b"],   ["A", "B", "C", "D"]),
        (["x", "y"],   ["s0", "s1", "s2", "s3"]),
        (["0", "1"],   ["e0", "e1", "e2", "e3"]),
        (["a", "b"],   ["p", "q", "r", "t"]),
    ]

# ---------------------------------------------------------------------------
# Formatador sem vazamento de nome
# ---------------------------------------------------------------------------

def _fmt_def(estados, alfabeto, q0, finais, delta_rows, nome="M"):
    """Formata definição formal usando nome neutro 'M'."""
    linhas = [
        f"Autômato M = (Q, Σ, δ, q₀, F) onde:",
        f"  Q = {{{', '.join(estados)}}}",
        f"  Σ = {{{', '.join(alfabeto)}}}",
        f"  q₀ = {q0}",
        f"  F = {{{', '.join(finais) if finais else '∅'}}}",
        "  δ:",
    ]
    for (orig, sym, dest) in delta_rows:
        linhas.append(f"    δ({orig}, {sym}) = {dest}")
    return "\n".join(linhas)

def _fmt_tabela(estados, alfabeto, delta_rows):
    """Formata tabela de transição."""
    header = "δ    | " + " | ".join(f"{s:^5}" for s in alfabeto)
    sep = "-" * len(header)
    rows = [header, sep]
    for q in estados:
        cells = []
        for s in alfabeto:
            dest = next((d for (o, sy, d) in delta_rows if o == q and sy == s), "—")
            cells.append(f"{dest:^5}")
        rows.append(f"{q:<4} | " + " | ".join(cells))
    return "\n".join(rows)

# ---------------------------------------------------------------------------
# FUNDAMENTOS — ~100 exemplos semânticos distintos
# ---------------------------------------------------------------------------

_FUNDAMENTOS_QA = [
    # Bloco 1: Definição formal
    ("O que é um Autômato Finito Determinístico (AFD)?",
     "Um AFD é uma estrutura matemática M = (Q, Σ, δ, q₀, F) com cinco componentes:\n"
     "• Q: conjunto finito não vazio de estados\n"
     "• Σ: alfabeto finito de símbolos de entrada\n"
     "• δ: Q × Σ → Q, função de transição total e determinística\n"
     "• q₀ ∈ Q: estado inicial único\n"
     "• F ⊆ Q: conjunto de estados de aceitação\n\n"
     "O AFD processa palavras símbolo a símbolo, seguindo exatamente uma transição por estado e símbolo. "
     "Aceita uma palavra se, ao consumi-la completamente a partir de q₀, chega a um estado em F."),

    ("Qual a diferença entre um AFD e um AFND?",
     "A diferença essencial é o determinismo da função de transição:\n\n"
     "AFD (Determinístico):\n"
     "• δ: Q × Σ → Q — para cada par (estado, símbolo) há exatamente um estado destino\n"
     "• Não admite ε-transições\n"
     "• A execução é única e determinística\n\n"
     "AFND (Não-Determinístico):\n"
     "• δ: Q × (Σ ∪ {ε}) → 𝒫(Q) — pode ter zero, um ou vários destinos\n"
     "• Admite ε-transições\n"
     "• Aceita se existe ao menos um caminho que leva a estado final\n\n"
     "Todo AFND pode ser convertido em um AFD equivalente (construção de subconjuntos), "
     "embora o AFD resultante possa ter exponencialmente mais estados."),

    ("O que significa dizer que um AFD reconhece uma linguagem L?",
     "Diz-se que um AFD M reconhece (ou aceita) a linguagem L se:\n"
     "  L(M) = {w ∈ Σ* | δ*(q₀, w) ∈ F}\n\n"
     "Onde δ* é a extensão da função de transição para palavras:\n"
     "  δ*(q, ε) = q\n"
     "  δ*(q, wa) = δ(δ*(q, w), a)\n\n"
     "Uma palavra w é aceita se a computação iniciada em q₀ termina em um estado final. "
     "O conjunto de todas as palavras aceitas constitui a linguagem reconhecida pelo autômato."),

    ("O que é a linguagem vazia ∅ e como um AFD pode reconhecê-la?",
     "A linguagem vazia ∅ é o conjunto que não contém nenhuma palavra, nem mesmo a palavra vazia ε.\n\n"
     "Um AFD reconhece ∅ quando não possui estados finais (F = ∅). "
     "Nesse caso, nenhuma computação pode terminar em estado de aceitação, então nenhuma palavra é aceita.\n\n"
     "Exemplo: M = ({q0}, {a}, δ, q0, ∅) com δ(q0, a) = q0\n"
     "L(M) = ∅, pois F é vazio."),

    ("O que é a palavra vazia ε e como um AFD a processa?",
     "A palavra vazia ε é a palavra de comprimento zero, sem nenhum símbolo.\n\n"
     "Ao processar ε, o AFD não realiza nenhuma transição: começa em q₀ e permanece em q₀.\n"
     "Portanto, ε é aceita pelo AFD se e somente se q₀ ∈ F.\n\n"
     "Formalmente: δ*(q₀, ε) = q₀\n"
     "• Se q₀ ∈ F → ε ∈ L(M)\n"
     "• Se q₀ ∉ F → ε ∉ L(M)"),

    ("O que é a função de transição estendida δ* em um AFD?",
     "A função δ* estende δ de símbolos individuais para palavras inteiras:\n\n"
     "Definição recursiva:\n"
     "  δ*(q, ε) = q              (caso base: palavra vazia não muda o estado)\n"
     "  δ*(q, wa) = δ(δ*(q, w), a) (caso recursivo: processa prefixo w, depois aplica δ com a)\n\n"
     "Exemplo com M = ({q0,q1}, {0,1}, δ, q0, {q1}) onde δ(q0,1)=q1, δ(q1,0)=q0:\n"
     "  δ*(q0, '10') = δ(δ*(q0,'1'), '0') = δ(q1, '0') = q0\n"
     "  → '10' não é aceita (q0 ∉ F)"),

    ("O que torna um AFD 'completo'?",
     "Um AFD é completo quando sua função de transição δ está definida para todos os pares (q, a) ∈ Q × Σ.\n\n"
     "Formalmente: ∀q ∈ Q, ∀a ∈ Σ: δ(q, a) está definido\n\n"
     "Importância: AFDs completos garantem que toda palavra de Σ* pode ser processada sem travar.\n\n"
     "Quando δ não está definida para algum par, o AFD é parcial. "
     "Para torná-lo completo, adiciona-se um estado-poço (sink state) qₚ onde todas as transições "
     "indefinidas são redirecionadas: δ(qₚ, a) = qₚ para todo a ∈ Σ."),

    ("O que é um estado acessível em um AFD?",
     "Um estado q é acessível se existe uma palavra w ∈ Σ* tal que δ*(q₀, w) = q, "
     "ou seja, q pode ser alcançado a partir do estado inicial.\n\n"
     "Estados inacessíveis (ou inúteis) nunca participam de nenhuma computação e "
     "podem ser removidos sem alterar a linguagem reconhecida.\n\n"
     "Algoritmo para encontrar estados acessíveis:\n"
     "1. Comece com Acessíveis = {q₀}\n"
     "2. Para cada q ∈ Acessíveis e cada a ∈ Σ, adicione δ(q,a) a Acessíveis\n"
     "3. Repita até estabilizar"),

    ("O que é um estado produtivo (ou co-acessível) em um AFD?",
     "Um estado q é produtivo se existe uma palavra w tal que δ*(q, w) ∈ F, "
     "ou seja, a partir de q é possível chegar a algum estado final.\n\n"
     "Todo estado final é trivialmente produtivo (w = ε).\n\n"
     "Estados não-produtivos (ou mortos) nunca contribuem para aceitar palavras. "
     "Junto com estados inacessíveis, podem ser eliminados na minimização do AFD."),

    ("O que é a minimização de um AFD?",
     "Minimização é o processo de obter o menor AFD equivalente a um dado AFD M (com menor número de estados).\n\n"
     "Resultado teórico: para cada linguagem regular L, existe um único AFD mínimo (a menos de isomorfismo).\n\n"
     "Algoritmo de particionamento (Myhill-Nerode):\n"
     "1. Remova estados inacessíveis\n"
     "2. Particione Q em {F} e {Q\\F}\n"
     "3. Refine: dois estados p, q são distinguíveis se existe w tal que δ*(p,w) ∈ F ⊕ δ*(q,w) ∈ F\n"
     "4. Repita até não haver mais refinamentos\n"
     "5. Cada classe de equivalência vira um estado do AFD mínimo"),

    ("O que é a equivalência de dois AFDs?",
     "Dois AFDs M₁ e M₂ são equivalentes se reconhecem a mesma linguagem: L(M₁) = L(M₂).\n\n"
     "Para verificar equivalência:\n"
     "1. Compute o produto dos dois autômatos (estados são pares (p,q))\n"
     "2. Verifique se algum estado do produto tem um componente final e outro não\n"
     "   (isso indicaria uma palavra aceita por um mas não pelo outro)\n\n"
     "Alternativamente: minimize ambos e compare as estruturas isomorfas."),

    ("O que é uma linguagem regular?",
     "Uma linguagem L ⊆ Σ* é regular se existe um AFD que a reconhece.\n\n"
     "Equivalentemente, L é regular se e somente se:\n"
     "• Existe um AFND que a reconhece\n"
     "• Existe uma expressão regular que a descreve\n"
     "• L é gerada por uma gramática regular\n\n"
     "Exemplos de linguagens regulares:\n"
     "• L = {w ∈ {0,1}* | w termina em 1}\n"
     "• L = {w ∈ {a,b}* | |w| é par}\n"
     "• L = {w ∈ {0,1}* | o número de 0s é múltiplo de 3}\n\n"
     "Linguagens não-regulares (Lema do Bombeamento):\n"
     "• L = {aⁿbⁿ | n ≥ 0} — requer memória ilimitada"),

    ("O que diz o Lema do Bombeamento para linguagens regulares?",
     "O Lema do Bombeamento é uma condição necessária para linguagens regulares. "
     "Ele é usado para provar que certas linguagens NÃO são regulares.\n\n"
     "Enunciado: Se L é regular, então existe uma constante p ≥ 1 tal que "
     "toda palavra w ∈ L com |w| ≥ p pode ser decomposta como w = xyz onde:\n"
     "  1. |xy| ≤ p\n"
     "  2. |y| ≥ 1\n"
     "  3. Para todo i ≥ 0: xyⁱz ∈ L\n\n"
     "Uso: para provar que L não é regular, supomos que L é regular, aplicamos o lema "
     "e chegamos a uma contradição (alguma palavra xyⁱz ∉ L para algum i)."),

    ("Qual é o papel do estado inicial em um AFD?",
     "O estado inicial q₀ ∈ Q é o ponto de partida de toda computação do AFD.\n\n"
     "Propriedades:\n"
     "• Deve ser exatamente um (por definição do AFD)\n"
     "• Deve pertencer a Q\n"
     "• A computação de qualquer palavra w começa aplicando δ(q₀, w[0])\n"
     "• Se q₀ ∈ F, então a palavra vazia ε é aceita\n\n"
     "Um AFD sem estado inicial seria um autômato parcialmente definido e não poderia processar palavras."),

    ("O que são os estados finais (de aceitação) em um AFD?",
     "Os estados finais F ⊆ Q são os estados onde a computação de uma palavra é considerada bem-sucedida.\n\n"
     "Regra de aceitação: a palavra w ∈ Σ* é aceita pelo AFD M se δ*(q₀, w) ∈ F.\n\n"
     "Casos especiais:\n"
     "• F = ∅: o AFD rejeita toda palavra (L(M) = ∅)\n"
     "• F = Q: o AFD aceita toda palavra de Σ* (L(M) = Σ*)\n"
     "• q₀ ∈ F: a palavra vazia ε é aceita\n\n"
     "Pode haver múltiplos estados finais, e eles não precisam ser necessariamente o único estado de aceitação."),

    ("Como se constrói um AFD para reconhecer a união de duas linguagens regulares?",
     "Dadas L₁ = L(M₁) e L₂ = L(M₂), constrói-se M para L₁ ∪ L₂ pelo produto dos autômatos:\n\n"
     "M = M₁ × M₂ = (Q₁×Q₂, Σ, δ, (q₀¹,q₀²), F)\n"
     "  δ((p,q), a) = (δ₁(p,a), δ₂(q,a))\n"
     "  F = {(p,q) | p ∈ F₁ OU q ∈ F₂}   (união)\n\n"
     "Para interseção: F = {(p,q) | p ∈ F₁ E q ∈ F₂}\n"
     "Para diferença L₁ \\ L₂: F = {(p,q) | p ∈ F₁ E q ∉ F₂}"),

    ("O que é o complemento de uma linguagem regular e como construir o AFD correspondente?",
     "O complemento de L reconhecida por M é L̄ = Σ* \\ L, e é também regular.\n\n"
     "Construção: a partir do AFD completo M para L, o AFD para L̄ é obtido simplesmente "
     "invertendo os estados finais:\n"
     "  M̄ = (Q, Σ, δ, q₀, Q \\ F)\n\n"
     "Atenção: M deve ser COMPLETO antes de inverter. Se δ for parcial, adicionar estado-poço "
     "antes de complementar, pois estados sem transição definida passam a ser estados de aceitação."),

    ("O que é o estado-poço (sink state) e por que é necessário?",
     "O estado-poço qₚ (também chamado estado morto ou lixo) é um estado não-final adicionado "
     "para tornar o AFD completo quando a função de transição original é parcial.\n\n"
     "Propriedades do estado-poço:\n"
     "• qₚ ∉ F (não é estado de aceitação)\n"
     "• δ(qₚ, a) = qₚ para todo a ∈ Σ (auto-laço em todos os símbolos)\n"
     "• Todas as transições indefinidas são redirecionadas para qₚ\n\n"
     "Importância: necessário para complementação e produto de autômatos, onde todos os estados "
     "precisam ter transições completas."),

    ("Como determinar se a linguagem de um AFD é infinita ou finita?",
     "A linguagem L(M) é infinita se e somente se o AFD possui um ciclo em um estado acessível e produtivo.\n\n"
     "Algoritmo:\n"
     "1. Remova estados inacessíveis\n"
     "2. Remova estados não-produtivos (que não alcançam F)\n"
     "3. Se o grafo restante contém um ciclo → L(M) é infinita\n"
     "4. Se não contém ciclo (é DAG) → L(M) é finita\n\n"
     "Intuição: um ciclo permite 'bombear' palavras de comprimentos arbitrários, gerando infinitos elementos."),

    ("O que é a concatenação de linguagens regulares e como construir o AFD?",
     "A concatenação de L₁ e L₂ é L₁·L₂ = {uv | u ∈ L₁ e v ∈ L₂}. É também regular.\n\n"
     "Construção direta com AFD é difícil. A abordagem padrão é:\n"
     "1. Converter M₁ e M₂ para expressões regulares r₁ e r₂\n"
     "2. Formar r₁r₂\n"
     "3. Converter r₁r₂ para AFND\n"
     "4. Determinizar o AFND (construção de subconjuntos) → AFD para L₁·L₂\n\n"
     "Alternativamente, construir um AFND com ε-transições dos estados finais de M₁ para o inicial de M₂."),

    ("O que é o fecho de Kleene de uma linguagem regular?",
     "O fecho de Kleene de L é L* = {w₁w₂...wₖ | k ≥ 0, wᵢ ∈ L}, incluindo ε (k=0).\n\n"
     "L* é regular se L é regular.\n\n"
     "Construção do AFND para L*:\n"
     "1. Comece com o AFND para L\n"
     "2. Adicione novo estado inicial q'₀ que é também final (para aceitar ε)\n"
     "3. Adicione ε-transições de cada estado final de L para q'₀\n\n"
     "Depois determinize para obter o AFD correspondente."),

    # Bloco 2: Propriedades e algoritmos
    ("Qual é a relação entre AFD e expressões regulares?",
     "Pelo Teorema de Kleene, as linguagens regulares são exatamente as linguagens descritas por expressões regulares:\n\n"
     "Expressão Regular → AFD:\n"
     "• ∅ → AFD sem estados finais\n"
     "• ε → AFD com q₀ ∈ F e auto-laços\n"
     "• a → AFD com dois estados, q₀→q₁ por a, F={q₁}\n"
     "• r|s → produto com estados finais de união\n"
     "• rs → concatenação via AFND+ε\n"
     "• r* → fecho de Kleene\n\n"
     "AFD → Expressão Regular:\n"
     "• Eliminar estados um a um (método de eliminação de estados)\n"
     "• Resultado: equações de Arden"),

    ("Como verificar se a linguagem de um AFD é vazia?",
     "L(M) = ∅ se e somente se nenhum estado final é acessível a partir de q₀.\n\n"
     "Algoritmo:\n"
     "1. Faça busca em profundidade (DFS) ou largura (BFS) a partir de q₀ no grafo do AFD\n"
     "2. Se algum estado em F for alcançado → L(M) ≠ ∅\n"
     "3. Se nenhum estado em F for alcançado → L(M) = ∅\n\n"
     "Complexidade: O(|Q| + |δ|)"),

    ("Como verificar se dois AFDs são equivalentes de forma eficiente?",
     "O método mais eficiente é o algoritmo de preenchimento de tabela (table-filling):\n\n"
     "1. Construa o produto M = M₁ × M₂\n"
     "2. Marque como distinguíveis todos os estados (p,q) onde p ∈ F₁ ⊕ q ∈ F₂\n"
     "3. Propague: se δ(p,a) e δ(q,a) são distinguíveis, então (p,q) também é\n"
     "4. Se o estado ((q₀¹,q₀²)) for marcado como distinguível → M₁ ≢ M₂\n"
     "5. Caso contrário → M₁ ≡ M₂\n\n"
     "Complexidade: O(|Q₁|·|Q₂|·|Σ|)"),

    ("O que é o teorema de Myhill-Nerode e qual é sua importância?",
     "O teorema de Myhill-Nerode fornece uma caracterização exata das linguagens regulares e "
     "o fundamento teórico para o AFD mínimo.\n\n"
     "Definição: Para L ⊆ Σ*, defina a relação de equivalência ≡_L:\n"
     "  x ≡_L y ↔ ∀z ∈ Σ*: (xz ∈ L ↔ yz ∈ L)\n\n"
     "Teorema: L é regular se e somente se ≡_L tem finitas classes de equivalência.\n\n"
     "O número de classes é exatamente o número de estados do AFD mínimo para L."),

    ("Por que o conjunto de estados Q de um AFD deve ser não-vazio?",
     "Por definição, todo AFD deve ter ao menos um estado: o estado inicial q₀.\n\n"
     "Se Q fosse vazio, não existiria q₀ ∈ Q, violando a definição formal.\n\n"
     "Além disso, sem estados não há computação possível — o autômato não poderia sequer iniciar "
     "o processamento de qualquer palavra.\n\n"
     "Portanto, |Q| ≥ 1 é uma condição necessária na definição de AFD."),

    # Bloco 3: Conceitos de simulação
    ("O que acontece quando um AFD processa uma palavra com símbolo fora do alfabeto?",
     "Em um AFD estritamente definido, o alfabeto Σ delimita os símbolos que a função de transição δ reconhece.\n\n"
     "Se uma palavra contém um símbolo a ∉ Σ, então δ(q, a) não está definida, e:\n"
     "• O AFD trava (em modelos parciais)\n"
     "• A palavra é rejeitada\n\n"
     "Em implementações práticas, símbolos fora do alfabeto causam erro ou são tratados como rejeição.\n\n"
     "Por isso, antes de simular uma palavra w em um AFD M = (Q, Σ, δ, q₀, F), deve-se verificar "
     "que todos os caracteres de w pertencem a Σ."),

    ("Como funciona a simulação passo a passo de uma palavra em um AFD?",
     "A simulação de w = a₁a₂...aₙ em M = (Q, Σ, δ, q₀, F) é:\n\n"
     "Passo 0: estado atual ← q₀\n"
     "Para i = 1 até n:\n"
     "  Passo i: estado atual ← δ(estado atual, aᵢ)\n"
     "Ao final: se estado atual ∈ F → aceita; caso contrário → rejeita\n\n"
     "Exemplo com M onde δ(q0,0)=q0, δ(q0,1)=q1, δ(q1,0)=q0, δ(q1,1)=q1, F={q1}:\n"
     "  Palavra '011':\n"
     "  • q0 →[0]→ q0 →[1]→ q1 →[1]→ q1 ∈ F → ACEITA"),

    ("Qual é a diferença entre rejeitar e travar em um AFD?",
     "• Rejeitar: a palavra foi totalmente processada e o estado final não está em F\n"
     "  → Resultado determinístico: a palavra não pertence à linguagem\n\n"
     "• Travar: o AFD encontra um símbolo para o qual δ não está definida\n"
     "  → Ocorre em AFDs parciais; implicitamente rejeira\n"
     "  → Em AFDs completos, travar não pode ocorrer\n\n"
     "AFDs completos nunca travam, apenas aceitam ou rejeitam após processar toda a entrada."),

    # Bloco 4: Questões de projeto
    ("Como construir um AFD que aceita exatamente palavras de comprimento par?",
     "Queremos L = {w ∈ Σ* | |w| é par} sobre algum alfabeto Σ = {a, b}.\n\n"
     "Estratégia: dois estados alternam a paridade do comprimento processado.\n\n"
     "M = (Q, Σ, δ, q0, F) onde:\n"
     "  Q = {q0, q1}\n"
     "  Σ = {a, b}\n"
     "  q₀ = q0 (comprimento par, incluindo 0)\n"
     "  F = {q0}\n"
     "  δ(q0, a) = δ(q0, b) = q1\n"
     "  δ(q1, a) = δ(q1, b) = q0\n\n"
     "Verificação:\n"
     "• ε: q0 ∈ F → aceita ✓ (|ε|=0, par)\n"
     "• 'a': q0→q1 ∉ F → rejeita ✓\n"
     "• 'ab': q0→q1→q0 ∈ F → aceita ✓"),

    ("Como projetar um AFD para reconhecer palavras que começam com um símbolo específico?",
     "Para L = {w ∈ {a,b}* | w começa com 'a'} (inclui 'a' simples):\n\n"
     "Estratégia: o primeiro símbolo determina o estado; após isso, aceitar tudo.\n\n"
     "M = ({q0, q_ok, q_rej}, {a, b}, δ, q0, {q_ok}) onde:\n"
     "  δ(q0, a) = q_ok    (começou com 'a' — aceitar restante)\n"
     "  δ(q0, b) = q_rej   (começou com 'b' — rejeitar tudo)\n"
     "  δ(q_ok, a) = q_ok\n"
     "  δ(q_ok, b) = q_ok\n"
     "  δ(q_rej, a) = q_rej\n"
     "  δ(q_rej, b) = q_rej\n\n"
     "Nota: a palavra vazia ε não começa com 'a' e não é aceita (q0 ∉ F)."),

    ("Como projetar um AFD para reconhecer palavras que terminam com um símbolo específico?",
     "Para L = {w ∈ {0,1}* | w termina com '1'}:\n\n"
     "Estratégia: dois estados registram o último símbolo visto.\n\n"
     "M = ({q0, q1}, {0, 1}, δ, q0, {q1}) onde:\n"
     "  δ(q0, 0) = q0   (último visto: 0 → não aceita)\n"
     "  δ(q0, 1) = q1   (último visto: 1 → aceita)\n"
     "  δ(q1, 0) = q0\n"
     "  δ(q1, 1) = q1\n\n"
     "Verificação:\n"
     "• '1': q0→q1 ∈ F → aceita ✓\n"
     "• '10': q0→q1→q0 ∉ F → rejeita ✓\n"
     "• '101': q0→q1→q0→q1 ∈ F → aceita ✓"),

    ("Como projetar um AFD para reconhecer a linguagem de todas as palavras sobre {a,b}?",
     "A linguagem Σ* = {a,b}* (todas as palavras sobre {a,b}) é reconhecida por um AFD trivial:\n\n"
     "M = ({q0}, {a, b}, δ, q0, {q0}) onde:\n"
     "  δ(q0, a) = q0\n"
     "  δ(q0, b) = q0\n\n"
     "O único estado q0 é inicial e final. Toda palavra, inclusive ε, é aceita.\n\n"
     "Esse é o menor possível para Σ*: um único estado com auto-laços em todos os símbolos."),

    ("Como projetar um AFD para reconhecer palavras contendo uma subcadeia específica?",
     "Para L = {w ∈ {a,b}* | w contém 'ab' como subcadeia}:\n\n"
     "Estratégia: rastrear o progresso na detecção de 'ab'.\n\n"
     "M = ({q0, q_a, q_ab}, {a,b}, δ, q0, {q_ab}) onde:\n"
     "  q0:   nenhum progresso\n"
     "  q_a:  já vimos 'a', esperando 'b'\n"
     "  q_ab: encontramos 'ab' (estado de aceitação — absorvente)\n\n"
     "  δ(q0,  a) = q_a,  δ(q0,  b) = q0\n"
     "  δ(q_a, a) = q_a,  δ(q_a, b) = q_ab\n"
     "  δ(q_ab,a) = q_ab, δ(q_ab,b) = q_ab\n\n"
     "Verificação: 'bab' → q0→q0→q_a→q_ab ∈ F → aceita ✓"),

    # Bloco 5: Comparações e fronteiras
    ("Qual é a relação entre AFD e gramáticas regulares?",
     "Pelo teorema fundamental, linguagens regulares, AFDs, AFNDs e gramáticas regulares são equivalentes.\n\n"
     "Gramática Regular Direita (GRD):\n"
     "• Produções da forma A → aB ou A → a ou A → ε\n"
     "• Cada produção consome um símbolo e vai para um único não-terminal\n\n"
     "Conversão GRD → AFD:\n"
     "• Cada não-terminal A vira um estado\n"
     "• A → aB vira δ(A, a) = B\n"
     "• A → a vira δ(A, a) = estado final\n"
     "• O símbolo inicial S vira q₀\n\n"
     "Essa correspondência mostra que AFDs são o mecanismo de reconhecimento das gramáticas do Tipo 3."),

    ("Qual é o limite do poder computacional dos AFDs?",
     "AFDs reconhecem exatamente as linguagens regulares — a menor classe na hierarquia de Chomsky.\n\n"
     "Limitações fundamentais:\n"
     "• Memória finita: o único 'registro' é o estado atual — não há pilha ou fita de trabalho\n"
     "• Não podem contar arbitrariamente: linguagens como {aⁿbⁿ} requerem memória ilimitada\n"
     "• Não reconhecem linguagens que exigem 'balancear' estruturas\n\n"
     "Hierarquia de poder:\n"
     "AFD ⊂ AP (Autômato com Pilha) ⊂ MT (Máquina de Turing)"),

    ("Por que {aⁿbⁿ | n ≥ 1} não é reconhecível por nenhum AFD?",
     "Por contradição, suponha que existe M = (Q, Σ, δ, q₀, F) com |Q| = k reconhecendo L = {aⁿbⁿ}.\n\n"
     "Considere as palavras a¹, a², ..., aᵏ⁺¹. São k+1 palavras processadas por M.\n"
     "Por pigeonhole, existem i ≠ j com δ*(q₀, aⁱ) = δ*(q₀, aʲ) = q.\n\n"
     "Então:\n"
     "  δ*(q₀, aⁱbⁱ) = δ*(q, bⁱ)\n"
     "  δ*(q₀, aʲbⁱ) = δ*(q, bⁱ)\n\n"
     "Ambas devem ter o mesmo resultado: como aⁱbⁱ ∈ L, δ*(q, bⁱ) ∈ F.\n"
     "Mas aʲbⁱ ∉ L (j ≠ i), contradição. Portanto, L não é regular."),

    ("O que é o isomorfismo entre dois AFDs?",
     "Dois AFDs M₁ = (Q₁, Σ, δ₁, q₀¹, F₁) e M₂ = (Q₂, Σ, δ₂, q₀², F₂) são isomorfos se existe\n"
     "uma bijeção φ: Q₁ → Q₂ tal que:\n"
     "  1. φ(q₀¹) = q₀²\n"
     "  2. q ∈ F₁ ↔ φ(q) ∈ F₂\n"
     "  3. φ(δ₁(q, a)) = δ₂(φ(q), a) para todo q ∈ Q₁, a ∈ Σ\n\n"
     "Autômatos isomorfos reconhecem a mesma linguagem e têm estrutura idêntica, "
     "diferindo apenas nos rótulos dos estados. São considerados essencialmente o mesmo AFD."),

    # Bloco 6: Questões de verificação e análise
    ("Como verificar se um AFD é determinístico?",
     "Para verificar o determinismo de um autômato M = (Q, Σ, δ, q₀, F):\n\n"
     "1. Para cada par (q, a) ∈ Q × Σ, verifique que δ(q, a) retorna exatamente um estado\n"
     "2. Não pode haver dois destinos para o mesmo par (q, a)\n"
     "3. Não pode haver ε-transições\n\n"
     "Se ∃ (q, a) tal que |{d | δ(q, a) = d}| > 1 → NÃO-DETERMINÍSTICO\n"
     "Se ∃ ε-transição → NÃO-DETERMINÍSTICO (AFND-ε)\n\n"
     "AFDs são por definição determinísticos; essa verificação é útil ao receber um autômato de entrada."),

    ("Como interpretar o diagrama de transição de um AFD?",
     "O diagrama de transição é a representação gráfica do AFD:\n\n"
     "Elementos:\n"
     "• Nós (círculos): representam os estados Q\n"
     "• Nó com seta entrando: estado inicial q₀\n"
     "• Nó com borda dupla: estado de aceitação ∈ F\n"
     "• Arestas rotuladas: cada aresta (q →ₐ p) representa δ(q, a) = p\n\n"
     "Leitura: siga as arestas de acordo com os símbolos da palavra de entrada, "
     "começando pelo estado inicial. Se terminar em estado de borda dupla, a palavra é aceita."),

    ("Qual é a complexidade de simular uma palavra em um AFD?",
     "A simulação de uma palavra w de comprimento n em um AFD M é O(n).\n\n"
     "Argumento:\n"
     "• Para cada símbolo aᵢ ∈ w, realiza-se exatamente uma consulta a δ: O(1) por passo\n"
     "• Total: n consultas → O(n)\n\n"
     "Essa linearidade é uma das grandes vantagens dos AFDs: o tempo de reconhecimento\n"
     "cresce apenas com o tamanho da entrada, independente do tamanho do autômato.\n\n"
     "Contraste: com backtracking em AFND, o tempo pode ser O(n · |Q|)."),
]


def _gerar_fundamentos() -> List[ExemploDataset]:
    exemplos = []
    for i, (pergunta, resposta) in enumerate(_FUNDAMENTOS_QA):
        exemplos.append(ExemploDataset(
            categoria="fundamentos",
            familia_canonica=f"fund_{i:03d}",
            messages=[
                {"role": "system", "content": SYSTEM_PROMPT},
                {"role": "user", "content": pergunta},
                {"role": "assistant", "content": resposta},
            ],
            metadados={"indice": i},
        ))
    return exemplos


# ---------------------------------------------------------------------------
# CONSTRUTOR DE FAMÍLIAS DE AFDS
# ---------------------------------------------------------------------------

def _build_afd_data(syms, sts, familia):
    """Retorna (spec, delta_rows, finais, q0, estados) para uma família."""
    s0, s1 = syms[0], syms[1]
    q0, q1, q2 = sts[0], sts[1], sts[2]
    q3 = sts[3] if len(sts) > 3 else None

    if familia == "termina_s0":
        # Aceita palavras que terminam em s0
        delta = [(q0, s0, q1), (q0, s1, q0), (q1, s0, q1), (q1, s1, q0)]
        return (q0, [q0, q1], [q1], delta)

    elif familia == "termina_s1":
        # Aceita palavras que terminam em s1
        delta = [(q0, s0, q0), (q0, s1, q1), (q1, s0, q0), (q1, s1, q1)]
        return (q0, [q0, q1], [q1], delta)

    elif familia == "comprimento_par":
        # Aceita palavras de comprimento par (inclusive ε)
        delta = [(q0, s0, q1), (q0, s1, q1), (q1, s0, q0), (q1, s1, q0)]
        return (q0, [q0, q1], [q0], delta)

    elif familia == "contem_s0s1":
        # Aceita palavras que contêm s0s1 como subcadeia
        delta = [
            (q0, s0, q1), (q0, s1, q0),
            (q1, s0, q1), (q1, s1, q2),
            (q2, s0, q2), (q2, s1, q2),
        ]
        return (q0, [q0, q1, q2], [q2], delta)

    elif familia == "inicia_s0":
        # Aceita palavras que começam com s0
        delta = [
            (q0, s0, q1), (q0, s1, q2),
            (q1, s0, q1), (q1, s1, q1),
            (q2, s0, q2), (q2, s1, q2),
        ]
        return (q0, [q0, q1, q2], [q1], delta)

    elif familia == "mult3_s0":
        # Aceita palavras onde número de s0 é múltiplo de 3
        delta = [
            (q0, s0, q1), (q0, s1, q0),
            (q1, s0, q2), (q1, s1, q1),
            (q2, s0, q0), (q2, s1, q2),
        ]
        return (q0, [q0, q1, q2], [q0], delta)

    elif familia == "sem_s1_consecutivo":
        # Aceita palavras sem s1 consecutivo
        delta = [
            (q0, s0, q0), (q0, s1, q1),
            (q1, s0, q0), (q1, s1, q2),
            (q2, s0, q2), (q2, s1, q2),
        ]
        return (q0, [q0, q1, q2], [q0, q1], delta)

    elif familia == "exatamente_dois_s0":
        # Aceita palavras com exatamente dois s0
        delta = [
            (q0, s0, q1), (q0, s1, q0),
            (q1, s0, q2), (q1, s1, q1),
            (q2, s0, q3), (q2, s1, q2),
            (q3, s0, q3), (q3, s1, q3),
        ]
        return (q0, [q0, q1, q2, q3], [q2], delta)

    elif familia == "inicia_igual_termina":
        # Aceita palavras onde primeiro e último símbolo são iguais (aproximação)
        # Implementação: q0=inicial, q_s0=leu s0 primeiro, q_s1=leu s1 primeiro
        # simplificada: começa e termina em s0, ou começa e termina em s1
        # 4 estados: q0 (inicial), q_a (começou s0, último s0), q_b (começou s0, último s1),
        #            q_c (começou s1, último s0), q_d (começou s1, último s1)
        # Mas temos só 4 sts aqui — usar q0,q1,q2,q3
        delta = [
            (q0, s0, q1), (q0, s1, q2),   # q0: inicial, leu primeiro símbolo
            (q1, s0, q1), (q1, s1, q3),   # q1: começou s0, último s0 → aceita
            (q2, s0, q3), (q2, s1, q2),   # q2: começou s1, último s1 → aceita
            (q3, s0, q1), (q3, s1, q2),   # q3: último s0 mas diferente do início (ou vice)
        ]
        # Aceitar q1 (começou s0, termina s0) e q2 (começou s1, termina s1)
        # mas isso é uma simplificação; para comprimento 1 (q0→q1 ou q0→q2) é aceito (mesmo início e fim)
        return (q0, [q0, q1, q2, q3], [q1, q2], delta)

    else:
        raise ValueError(f"Família desconhecida: {familia}")


FAMILIAS = [
    "termina_s0", "termina_s1", "comprimento_par",
    "contem_s0s1", "inicia_s0", "mult3_s0",
    "sem_s1_consecutivo", "exatamente_dois_s0",
]


# ---------------------------------------------------------------------------
# GERADORES POR CATEGORIA
# ---------------------------------------------------------------------------

def _gerar_interpretacao(syms, sts, familia, q0_st, estados, finais, delta) -> List[ExemploDataset]:
    s0, s1 = syms[0], syms[1]
    q0 = q0_st
    alfa = syms[:2]

    desc_familiar = {
        "termina_s0": f"palavras que terminam com '{s0}'",
        "termina_s1": f"palavras que terminam com '{s1}'",
        "comprimento_par": "palavras de comprimento par (incluindo a palavra vazia ε)",
        "contem_s0s1": f"palavras que contêm '{s0}{s1}' como subcadeia",
        "inicia_s0": f"palavras que começam com '{s0}'",
        "mult3_s0": f"palavras onde o número de ocorrências de '{s0}' é múltiplo de 3",
        "sem_s1_consecutivo": f"palavras sem '{s1}' consecutivo",
        "exatamente_dois_s0": f"palavras com exatamente dois '{s0}'",
    }.get(familia, "palavras com uma propriedade específica")

    tabela = _fmt_tabela(estados, alfa, delta)
    definicao = _fmt_def(estados, alfa, q0, finais, delta)

    pergunta = (
        f"Analise o seguinte autômato e determine qual linguagem ele reconhece:\n\n"
        f"{definicao}\n\n"
        f"Descreva informalmente a linguagem L(M), dê exemplos de palavras aceitas e rejeitadas, "
        f"e explique o papel de cada estado."
    )

    resposta_partes = [
        f"**Linguagem reconhecida:** L(M) é o conjunto de {desc_familiar} sobre o alfabeto "
        f"Σ = {{{', '.join(alfa)}}}.",
        "",
        "**Tabela de transição:**",
        "```",
        tabela,
        "```",
        "",
        "**Papel de cada estado:**",
    ]

    # Papeis específicos por família
    if familia == "termina_s0":
        papeis_fam = {
            estados[0]: f"estado inicial — último símbolo visto foi '{s1}' (ou nenhum)",
            estados[1]: f"último símbolo visto foi '{s0}' — estado de aceitação",
        }
    elif familia == "termina_s1":
        papeis_fam = {
            estados[0]: f"estado inicial — último símbolo visto foi '{s0}' (ou nenhum)",
            estados[1]: f"último símbolo visto foi '{s1}' — estado de aceitação",
        }
    elif familia == "comprimento_par":
        papeis_fam = {
            estados[0]: "comprimento processado até agora é par — estado de aceitação",
            estados[1]: "comprimento processado até agora é ímpar",
        }
    elif familia == "contem_s0s1":
        papeis_fam = {
            estados[0]: f"nenhum progresso na detecção de '{s0}{s1}'",
            estados[1]: f"vimos '{s0}', aguardando '{s1}'",
            estados[2]: f"subcadeia '{s0}{s1}' encontrada — estado de aceitação (absorvente)",
        }
    elif familia == "inicia_s0":
        papeis_fam = {
            estados[0]: f"estado inicial — primeiro símbolo ainda não lido",
            estados[1]: f"primeiro símbolo foi '{s0}' — estado de aceitação (absorvente)",
            estados[2]: f"primeiro símbolo foi '{s1}' — estado de rejeição (absorvente)",
        }
    elif familia == "mult3_s0":
        papeis_fam = {
            estados[0]: f"número de '{s0}' visto ≡ 0 (mod 3) — estado de aceitação",
            estados[1]: f"número de '{s0}' visto ≡ 1 (mod 3)",
            estados[2]: f"número de '{s0}' visto ≡ 2 (mod 3)",
        }
    elif familia == "sem_s1_consecutivo":
        papeis_fam = {
            estados[0]: f"estado inicial ou após '{s0}' — sem '{s1}' recente",
            estados[1]: f"vimos exatamente um '{s1}', aguardando próximo símbolo",
            estados[2]: f"vimos '{s1}{s1}' — estado de rejeição (absorvente)",
        }
    elif familia == "exatamente_dois_s0":
        papeis_fam = {
            estados[0]: f"zero '{s0}' vistos",
            estados[1]: f"exatamente um '{s0}' visto",
            estados[2]: f"exatamente dois '{s0}' vistos — estado de aceitação",
            estados[3]: f"três ou mais '{s0}' vistos — rejeição (absorvente)",
        }
    else:
        papeis_fam = {}

    for est in estados:
        papel = papeis_fam.get(est, "estado auxiliar")
        resposta_partes.append(f"• **{est}**: {papel}")

    resposta_partes += [
        "",
        "**Exemplos de palavras aceitas:**",
    ]

    # Simulação de exemplos
    spec = EspecificacaoAFD(
        estados=set(estados), alfabeto=set(alfa),
        transicoes=[Transicao(o, s, d) for (o, s, d) in delta],
        estado_inicial=q0, estados_finais=set(finais)
    )
    validacao = validar_especificacao_afd(spec)
    if validacao.valido_como_afd:
        afd = AFD.de_especificacao(spec)
        palavras_teste = ["", s0, s1, s0+s1, s1+s0, s0+s0, s1+s1, s0+s1+s0, s1+s0+s1]
        aceitas = [w for w in palavras_teste if afd.simular(w).aceita]
        rejeitadas = [w for w in palavras_teste if not afd.simular(w).aceita]
        ex_aceitas = [f"'{w}'" if w else "'ε'" for w in aceitas[:3]]
        ex_rejeitadas = [f"'{w}'" if w else "'ε'" for w in rejeitadas[:3]]
        resposta_partes.append(", ".join(ex_aceitas) if ex_aceitas else "(nenhuma nas testadas)")
        resposta_partes += ["", "**Exemplos de palavras rejeitadas:**"]
        resposta_partes.append(", ".join(ex_rejeitadas) if ex_rejeitadas else "(nenhuma nas testadas)")

    return [ExemploDataset(
        categoria="interpretacao",
        familia_canonica=familia,
        messages=[
            {"role": "system", "content": SYSTEM_PROMPT},
            {"role": "user", "content": pergunta},
            {"role": "assistant", "content": "\n".join(resposta_partes)},
        ],
        metadados={"familia": familia, "alfabeto": alfa, "estados": estados},
    )]


def _gerar_construcao(syms, sts, familia) -> List[ExemploDataset]:
    s0, s1 = syms[0], syms[1]
    alfa = syms[:2]

    desc_familiar = {
        "termina_s0": f"palavras sobre Σ = {{{s0},{s1}}} que terminam com '{s0}'",
        "termina_s1": f"palavras sobre Σ = {{{s0},{s1}}} que terminam com '{s1}'",
        "comprimento_par": f"palavras sobre Σ = {{{s0},{s1}}} de comprimento par",
        "contem_s0s1": f"palavras sobre Σ = {{{s0},{s1}}} que contêm '{s0}{s1}' como subcadeia",
        "inicia_s0": f"palavras sobre Σ = {{{s0},{s1}}} que começam com '{s0}'",
        "mult3_s0": f"palavras sobre Σ = {{{s0},{s1}}} onde o número de '{s0}' é múltiplo de 3",
        "sem_s1_consecutivo": f"palavras sobre Σ = {{{s0},{s1}}} sem '{s1}' consecutivos",
        "exatamente_dois_s0": f"palavras sobre Σ = {{{s0},{s1}}} com exatamente dois '{s0}'",
    }.get(familia, "palavras com uma propriedade específica")

    pergunta = f"Construa um AFD que reconheça a linguagem de {desc_familiar}."

    q0_st, estados, finais, delta = _build_afd_data(syms, sts, familia)
    definicao = _fmt_def(estados, alfa, q0_st, finais, delta)
    tabela = _fmt_tabela(estados, alfa, delta)

    estrategia = {
        "termina_s0": f"usar dois estados para rastrear o último símbolo: {sts[0]} (último foi '{s1}' ou nenhum) e {sts[1]} (último foi '{s0}').",
        "termina_s1": f"usar dois estados para rastrear o último símbolo: {sts[0]} (último foi '{s0}' ou nenhum) e {sts[1]} (último foi '{s1}').",
        "comprimento_par": f"alternar entre dois estados a cada símbolo lido: {sts[0]} (comprimento par) e {sts[1]} (comprimento ímpar).",
        "contem_s0s1": f"rastrear progresso na detecção de '{s0}{s1}': 0 caracteres, 1 caractere, encontrado.",
        "inicia_s0": f"o primeiro símbolo define o destino: se '{s0}' → estado de aceitação absorvente; se '{s1}' → estado de rejeição absorvente.",
        "mult3_s0": f"usar três estados representando o resíduo 0, 1, 2 do número de '{s0}' visto.",
        "sem_s1_consecutivo": f"rastrear o símbolo mais recente: após '{s1}', aguardar próximo; se outro '{s1}' chegar, ir para estado de rejeição absorvente.",
        "exatamente_dois_s0": f"contar '{s0}': quatro estados para 0, 1, 2, ≥3 ocorrências.",
    }.get(familia, "identificar as propriedades relevantes e criar estados que as rastreiem.")

    resposta = (
        f"**Estratégia de construção:** {estrategia}\n\n"
        f"**Autômato construído:**\n{definicao}\n\n"
        f"**Tabela de transição:**\n```\n{tabela}\n```\n\n"
        f"**Verificação:**\n"
        f"• Estados: Q = {{{', '.join(estados)}}}\n"
        f"• Estado inicial: {q0_st}\n"
        f"• Estados finais: F = {{{', '.join(finais)}}}\n"
        f"• Total de transições: {len(delta)} ({len(estados)} estados × {len(alfa)} símbolos = "
        f"{len(estados)*len(alfa)} esperadas — AFD completo)\n\n"
        f"O autômato é **completo** e **determinístico**: para cada par (estado, símbolo) há exatamente um destino definido."
    )

    return [ExemploDataset(
        categoria="construcao",
        familia_canonica=familia,
        messages=[
            {"role": "system", "content": SYSTEM_PROMPT},
            {"role": "user", "content": pergunta},
            {"role": "assistant", "content": resposta},
        ],
        metadados={"familia": familia, "alfabeto": alfa, "estados": sts},
    )]


def _gerar_simulacao(syms, sts, familia) -> List[ExemploDataset]:
    s0, s1 = syms[0], syms[1]
    alfa = syms[:2]
    q0_st, estados, finais, delta = _build_afd_data(syms, sts, familia)

    spec = EspecificacaoAFD(
        estados=set(estados), alfabeto=set(alfa),
        transicoes=[Transicao(o, s, d) for (o, s, d) in delta],
        estado_inicial=q0_st, estados_finais=set(finais)
    )
    if not validar_especificacao_afd(spec).valido_como_afd:
        return []

    afd = AFD.de_especificacao(spec)

    palavras_candidatas = [
        "", s0, s1, s0+s0, s0+s1, s1+s0, s1+s1,
        s0+s0+s0, s0+s0+s1, s0+s1+s0, s1+s0+s0,
        s1+s1+s0, s1+s0+s1, s0+s1+s1, s1+s1+s1,
    ]

    aceitas_exemplos = [w for w in palavras_candidatas if afd.simular(w).aceita][:2]
    rejeitadas_exemplos = [w for w in palavras_candidatas if not afd.simular(w).aceita][:2]

    definicao = _fmt_def(estados, alfa, q0_st, finais, delta)
    exemplos = []

    for palavra in aceitas_exemplos + rejeitadas_exemplos:
        res = afd.simular(palavra)
        passos_str = []
        estado_atual = q0_st
        for i, sym in enumerate(palavra):
            prox = next((d for (o, s, d) in delta if o == estado_atual and s == sym), None)
            passos_str.append(f"  Passo {i+1}: δ({estado_atual}, {sym}) = {prox}")
            estado_atual = prox if prox else estado_atual

        exibir_palavra = f"'{palavra}'" if palavra else "ε (palavra vazia)"
        pergunta = (
            f"Simule passo a passo a palavra {exibir_palavra} no autômato M abaixo e diga se ela é aceita ou rejeitada.\n\n"
            f"{definicao}"
        )

        conclusao = (
            f"A palavra {exibir_palavra} **é ACEITA** por M, pois δ*({q0_st}, {exibir_palavra}) = {estado_atual} ∈ F = {{{', '.join(finais)}}}."
            if res.aceita else
            f"A palavra {exibir_palavra} **é REJEITADA** por M, pois δ*({q0_st}, {exibir_palavra}) = {estado_atual} ∉ F = {{{', '.join(finais)}}}."
        )

        if palavra == "":
            passos_descricao = f"  A palavra é vazia (ε): nenhuma transição é realizada. Estado final = {q0_st}."
        else:
            passos_descricao = "\n".join(passos_str)

        resposta = (
            f"**Simulação de {exibir_palavra} em M:**\n\n"
            f"Estado inicial: {q0_st}\n"
            f"{passos_descricao}\n\n"
            f"Estado ao final: **{estado_atual}**\n"
            f"F = {{{', '.join(finais)}}}\n\n"
            f"{conclusao}"
        )

        exemplos.append(ExemploDataset(
            categoria="simulacao",
            familia_canonica=familia,
            messages=[
                {"role": "system", "content": SYSTEM_PROMPT},
                {"role": "user", "content": pergunta},
                {"role": "assistant", "content": resposta},
            ],
            metadados={"familia": familia, "palavra": palavra, "aceita": res.aceita},
        ))

    return exemplos


# ---------------------------------------------------------------------------
# ANÁLISE DE ERROS — Formato tutor 5 passos + novos tipos
# ---------------------------------------------------------------------------

_ERROS_TUTOR = [
    # --- NAO_DETERMINISMO ---
    {
        "familia_canonica": "erro_nao_determinismo",
        "tipo_erro": "NAO_DETERMINISMO",
        "descricao_contexto": "Um estudante propôs o seguinte autômato M para reconhecer palavras sobre {0,1} que terminam em '1'. "
                              "Verifique se M é um AFD válido.",
        "estados": ["q0", "q1"],
        "alfabeto": ["0", "1"],
        "q0": "q0",
        "finais": ["q1"],
        "delta_errado": [("q0", "0", "q0"), ("q0", "1", "q0"), ("q0", "1", "q1"), ("q1", "0", "q0"), ("q1", "1", "q1")],
        "delta_correto": [("q0", "0", "q0"), ("q0", "1", "q1"), ("q1", "0", "q0"), ("q1", "1", "q1")],
        "resposta_tutor": (
            "**1. Problema identificado:**\n"
            "O autômato M não é determinístico. Existem duas transições a partir do estado q0 lendo o símbolo '1': "
            "δ(q0, 1) = q0 e δ(q0, 1) = q1 simultaneamente.\n\n"
            "**2. Por que isso invalida o AFD:**\n"
            "Por definição, a função de transição de um AFD deve ser total e *determinística*: "
            "para cada par (estado, símbolo) ∈ Q × Σ, deve existir exatamente um estado destino. "
            "Ter duas saídas para o mesmo par viola o caráter determinístico — o autômato não sabe qual caminho seguir.\n\n"
            "**3. Parte da definição formal afetada:**\n"
            "δ: Q × Σ → Q (deve ser uma função, não uma relação). "
            "A função não está bem definida para o par (q0, '1').\n\n"
            "**4. Como corrigir:**\n"
            "Elimine a transição redundante. Para reconhecer palavras que terminam em '1', "
            "basta: δ(q0, 1) = q1 (vai para o estado de aceitação). A transição δ(q0, 1) = q0 deve ser removida.\n\n"
            "**5. Definição corrigida:**\n"
            "M = ({q0, q1}, {0,1}, δ, q0, {q1}) onde:\n"
            "  δ(q0, 0) = q0\n"
            "  δ(q0, 1) = q1\n"
            "  δ(q1, 0) = q0\n"
            "  δ(q1, 1) = q1\n\n"
            "Agora δ é uma função total e determinística: cada par (estado, símbolo) tem exatamente um destino."
        ),
    },
    # --- AFD_INCOMPLETO ---
    {
        "familia_canonica": "erro_afd_incompleto",
        "tipo_erro": "AFD_INCOMPLETO",
        "descricao_contexto": "Um estudante propôs o seguinte autômato M para reconhecer palavras sobre {a,b} que contêm 'ab'. "
                              "Verifique se M está corretamente definido.",
        "estados": ["A", "B", "C"],
        "alfabeto": ["a", "b"],
        "q0": "A",
        "finais": ["C"],
        "delta_errado": [("A", "a", "B"), ("B", "b", "C"), ("C", "a", "C"), ("C", "b", "C")],
        "delta_correto": [
            ("A", "a", "B"), ("A", "b", "A"),
            ("B", "a", "B"), ("B", "b", "C"),
            ("C", "a", "C"), ("C", "b", "C"),
        ],
        "resposta_tutor": (
            "**1. Problema identificado:**\n"
            "O autômato M é incompleto: faltam transições para os pares (A, b) e (B, a). "
            "Ou seja, se a entrada for 'b' no estado A ou 'a' no estado B, o autômato trava sem definição.\n\n"
            "**2. Por que isso invalida o AFD:**\n"
            "Um AFD deve ter função de transição *total*: δ: Q × Σ → Q deve estar definida para "
            "todo par (q, a) ∈ Q × Σ. Com transições ausentes, palavras como 'b' ou 'aba' "
            "não podem ser processadas, e o comportamento do autômato fica indefinido.\n\n"
            "**3. Parte da definição formal afetada:**\n"
            "δ deve ser uma função *total* de Q × Σ em Q. Os pares (A,'b') e (B,'a') estão fora do domínio de δ.\n\n"
            "**4. Como corrigir:**\n"
            "Adicione as transições faltantes. Para o reconhecimento de 'ab':\n"
            "• δ(A, b) = A: ainda não vimos 'a', continuar no estado inicial\n"
            "• δ(B, a) = B: vimos 'a', e outro 'a' mantém o progresso no estado B\n\n"
            "**5. Definição corrigida:**\n"
            "M = ({A, B, C}, {a,b}, δ, A, {C}) onde:\n"
            "  δ(A, a) = B,  δ(A, b) = A\n"
            "  δ(B, a) = B,  δ(B, b) = C\n"
            "  δ(C, a) = C,  δ(C, b) = C\n\n"
            "Agora δ tem 3 × 2 = 6 transições definidas — AFD completo e determinístico."
        ),
    },
    # --- ESTADO_INICIAL_FORA_DE_Q ---
    {
        "familia_canonica": "erro_estado_inicial_fora_q",
        "tipo_erro": "ESTADO_INICIAL_FORA_DE_Q",
        "descricao_contexto": "Um estudante definiu o seguinte autômato M. Verifique se ele está corretamente especificado.",
        "estados": ["p", "q"],
        "alfabeto": ["0", "1"],
        "q0": "r",
        "finais": ["q"],
        "delta_errado": [("p", "0", "p"), ("p", "1", "q"), ("q", "0", "p"), ("q", "1", "q")],
        "delta_correto": None,
        "resposta_tutor": (
            "**1. Problema identificado:**\n"
            "O estado inicial declarado é 'r', mas 'r' não pertence ao conjunto de estados Q = {p, q}. "
            "O estado inicial está fora de Q.\n\n"
            "**2. Por que isso invalida o AFD:**\n"
            "Por definição, o estado inicial q₀ deve satisfazer q₀ ∈ Q. "
            "Se q₀ ∉ Q, o autômato não tem um ponto de partida válido para a computação. "
            "Nenhuma palavra pode ser processada, pois não existe estado em que começar.\n\n"
            "**3. Parte da definição formal afetada:**\n"
            "A condição q₀ ∈ Q na definição M = (Q, Σ, δ, q₀, F) é violada: "
            "'r' ∉ {p, q} = Q.\n\n"
            "**4. Como corrigir:**\n"
            "Duas alternativas:\n"
            "a) Escolher como estado inicial um estado existente em Q: por exemplo, q₀ = p.\n"
            "b) Adicionar 'r' a Q e definir todas as transições de 'r'.\n\n"
            "**5. Definição corrigida (opção a):**\n"
            "M = ({p, q}, {0,1}, δ, p, {q}) onde:\n"
            "  δ(p, 0) = p\n"
            "  δ(p, 1) = q\n"
            "  δ(q, 0) = p\n"
            "  δ(q, 1) = q\n\n"
            "Agora q₀ = p ∈ Q = {p, q}, satisfazendo a restrição formal."
        ),
    },
    # --- TRANSICAO_ORIGEM_INVALIDA ---
    {
        "familia_canonica": "erro_transicao_origem_invalida",
        "tipo_erro": "TRANSICAO_ORIGEM_INVALIDA",
        "descricao_contexto": "Um estudante propôs o seguinte autômato M. Avalie se a função de transição está corretamente definida.",
        "estados": ["s0", "s1"],
        "alfabeto": ["a", "b"],
        "q0": "s0",
        "finais": ["s1"],
        "delta_errado": [("s0", "a", "s1"), ("s0", "b", "s0"), ("s1", "a", "s0"), ("s1", "b", "s1"), ("s2", "a", "s0")],
        "delta_correto": None,
        "resposta_tutor": (
            "**1. Problema identificado:**\n"
            "Existe uma transição cuja origem é o estado 's2', mas 's2' não pertence ao conjunto "
            "de estados Q = {s0, s1}. A transição δ(s2, a) = s0 é inválida.\n\n"
            "**2. Por que isso invalida o AFD:**\n"
            "A função de transição δ deve ter domínio Q × Σ. Incluir um estado de origem "
            "fora de Q é uma contradição: não existe tal estado no autômato, portanto essa "
            "transição nunca pode ser utilizada e indica erro de especificação.\n\n"
            "**3. Parte da definição formal afetada:**\n"
            "δ: Q × Σ → Q. O par (s2, a) não pertence ao domínio Q × Σ, pois s2 ∉ Q.\n\n"
            "**4. Como corrigir:**\n"
            "Duas alternativas:\n"
            "a) Remover a transição espúria δ(s2, a) = s0.\n"
            "b) Adicionar 's2' a Q e definir todas as suas transições restantes.\n\n"
            "**5. Definição corrigida (opção a — removendo a transição inválida):**\n"
            "M = ({s0, s1}, {a,b}, δ, s0, {s1}) onde:\n"
            "  δ(s0, a) = s1\n"
            "  δ(s0, b) = s0\n"
            "  δ(s1, a) = s0\n"
            "  δ(s1, b) = s1\n\n"
            "Agora δ tem domínio exatamente Q × Σ = {s0,s1} × {a,b}, com 4 transições bem-definidas."
        ),
    },
    # --- TRANSICAO_DESTINO_INVALIDO ---
    {
        "familia_canonica": "erro_transicao_destino_invalido",
        "tipo_erro": "TRANSICAO_DESTINO_INVALIDO",
        "descricao_contexto": "Analise o seguinte autômato M proposto por um estudante e identifique problemas na especificação.",
        "estados": ["e0", "e1", "e2"],
        "alfabeto": ["x", "y"],
        "q0": "e0",
        "finais": ["e2"],
        "delta_errado": [
            ("e0", "x", "e1"), ("e0", "y", "e0"),
            ("e1", "x", "e1"), ("e1", "y", "e3"),
            ("e2", "x", "e2"), ("e2", "y", "e2"),
        ],
        "delta_correto": None,
        "resposta_tutor": (
            "**1. Problema identificado:**\n"
            "A transição δ(e1, y) = e3 tem como destino o estado 'e3', que não pertence ao "
            "conjunto de estados Q = {e0, e1, e2}. O estado destino é inválido.\n\n"
            "**2. Por que isso invalida o AFD:**\n"
            "A função de transição δ deve ter contradomínio Q: todo destino de δ deve ser "
            "um estado existente em Q. Um destino fora de Q cria uma referência a um estado "
            "inexistente, tornando a especificação inconsistente e não computável.\n\n"
            "**3. Parte da definição formal afetada:**\n"
            "δ: Q × Σ → Q. O valor δ(e1, y) = e3 viola o contradomínio: e3 ∉ Q = {e0,e1,e2}.\n\n"
            "**4. Como corrigir:**\n"
            "Substituir 'e3' por um estado válido ∈ Q. Se a intenção era ir para e2 "
            "(estado de aceitação) ao ler 'y' em e1:\n"
            "  δ(e1, y) = e2\n"
            "Ou, se a intenção era rejeitar e continuar sem aceitar, adicionar 'e3' a Q com "
            "as transições necessárias (auto-laços de rejeição).\n\n"
            "**5. Definição corrigida (interpretando e1 como estado de progresso para e2):**\n"
            "M = ({e0, e1, e2}, {x,y}, δ, e0, {e2}) onde:\n"
            "  δ(e0, x) = e1,  δ(e0, y) = e0\n"
            "  δ(e1, x) = e1,  δ(e1, y) = e2\n"
            "  δ(e2, x) = e2,  δ(e2, y) = e2\n\n"
            "Agora δ tem contradomínio ⊆ Q = {e0,e1,e2}, com 6 transições válidas."
        ),
    },
    # --- SEM_ESTADOS_FINAIS ---
    {
        "familia_canonica": "erro_sem_estados_finais",
        "tipo_erro": "SEM_ESTADOS_FINAIS",
        "descricao_contexto": "Um estudante afirmou ter construído um AFD que reconhece a linguagem L = {01, 10} sobre Σ = {0,1}. "
                              "Verifique o autômato proposto.",
        "estados": ["q0", "q1", "q2"],
        "alfabeto": ["0", "1"],
        "q0": "q0",
        "finais": [],
        "delta_errado": [
            ("q0", "0", "q1"), ("q0", "1", "q2"),
            ("q1", "1", "q2"), ("q1", "0", "q0"),
            ("q2", "0", "q1"), ("q2", "1", "q0"),
        ],
        "delta_correto": None,
        "resposta_tutor": (
            "**1. Problema identificado:**\n"
            "O autômato M não possui estados finais: F = ∅. Consequentemente, nenhuma palavra "
            "pode ser aceita, o que contradiz a afirmação de que M reconhece L = {01, 10}.\n\n"
            "**2. Por que isso invalida a afirmação:**\n"
            "A condição de aceitação de um AFD é: a palavra w é aceita se δ*(q₀, w) ∈ F. "
            "Se F = ∅, então δ*(q₀, w) ∈ F é sempre falso, e L(M) = ∅ — não L = {01, 10}.\n\n"
            "**3. Parte da definição formal afetada:**\n"
            "F ⊆ Q é o conjunto de estados de aceitação. Com F = ∅, o autômato rejeita tudo, "
            "independente da estrutura de δ.\n\n"
            "**4. Como corrigir:**\n"
            "Identifique em quais estados o autômato deve parar após '01' e '10', e marque-os como finais.\n"
            "Verificação: δ*(q0, '01') = δ(δ(q0,'0'),'1') = δ(q1,'1') = q2\n"
            "             δ*(q0, '10') = δ(δ(q0,'1'),'0') = δ(q2,'0') = q1\n"
            "Portanto, F deve ser {q1, q2}.\n\n"
            "**5. Definição corrigida:**\n"
            "M = ({q0, q1, q2}, {0,1}, δ, q0, {q1, q2}) onde:\n"
            "  δ(q0, 0) = q1,  δ(q0, 1) = q2\n"
            "  δ(q1, 1) = q2,  δ(q1, 0) = q0\n"
            "  δ(q2, 0) = q1,  δ(q2, 1) = q0\n\n"
            "Atenção: Este AFD aceita mais palavras que apenas '01' e '10' devido aos ciclos. "
            "Para reconhecer exatamente L = {01, 10} seria necessária uma construção com estado-poço."
        ),
    },
    # --- ESTADOS_FINAIS_FORA_DE_Q ---
    {
        "familia_canonica": "erro_estados_finais_fora_q",
        "tipo_erro": "ESTADOS_FINAIS_FORA_DE_Q",
        "descricao_contexto": "Um estudante submeteu o autômato M abaixo. Avalie se a especificação está correta.",
        "estados": ["p", "q", "r"],
        "alfabeto": ["0", "1"],
        "q0": "p",
        "finais": ["r", "t"],
        "delta_errado": [
            ("p", "0", "q"), ("p", "1", "p"),
            ("q", "0", "q"), ("q", "1", "r"),
            ("r", "0", "p"), ("r", "1", "r"),
        ],
        "delta_correto": None,
        "resposta_tutor": (
            "**1. Problema identificado:**\n"
            "O conjunto de estados finais F = {r, t} contém o estado 't', que não pertence "
            "a Q = {p, q, r}. O estado final 't' está fora de Q.\n\n"
            "**2. Por que isso invalida o AFD:**\n"
            "Por definição, F ⊆ Q. Se algum elemento de F não está em Q, a condição de "
            "aceitação δ*(q₀, w) ∈ F pode referenciar estados inexistentes, tornando a "
            "especificação inconsistente.\n\n"
            "**3. Parte da definição formal afetada:**\n"
            "A restrição F ⊆ Q é violada: 't' ∈ F mas 't' ∉ Q = {p, q, r}.\n\n"
            "**4. Como corrigir:**\n"
            "Duas alternativas:\n"
            "a) Remover 't' de F: F = {r}\n"
            "b) Adicionar 't' a Q e definir todas as suas transições\n\n"
            "**5. Definição corrigida (opção a):**\n"
            "M = ({p, q, r}, {0,1}, δ, p, {r}) onde:\n"
            "  δ(p, 0) = q,  δ(p, 1) = p\n"
            "  δ(q, 0) = q,  δ(q, 1) = r\n"
            "  δ(r, 0) = p,  δ(r, 1) = r\n\n"
            "Agora F = {r} ⊆ Q = {p,q,r}."
        ),
    },
    # --- NAO_DETERMINISMO (variante 2) ---
    {
        "familia_canonica": "erro_nao_determinismo_v2",
        "tipo_erro": "NAO_DETERMINISMO",
        "descricao_contexto": "Um estudante propôs o seguinte autômato M sobre Σ = {a,b}. Verifique se M é um AFD válido.",
        "estados": ["A", "B", "C"],
        "alfabeto": ["a", "b"],
        "q0": "A",
        "finais": ["C"],
        "delta_errado": [
            ("A", "a", "B"), ("A", "a", "C"), ("A", "b", "A"),
            ("B", "a", "B"), ("B", "b", "C"),
            ("C", "a", "C"), ("C", "b", "C"),
        ],
        "delta_correto": None,
        "resposta_tutor": (
            "**1. Problema identificado:**\n"
            "O autômato M apresenta não-determinismo no estado A ao ler o símbolo 'a': "
            "há duas transições definidas, δ(A, a) = B e δ(A, a) = C.\n\n"
            "**2. Por que isso invalida o AFD:**\n"
            "Em um AFD, a função de transição δ: Q × Σ → Q deve associar a cada par (estado, símbolo) "
            "um único estado de destino. Dois destinos possíveis tornam a computação ambígua (característica de AFND).\n\n"
            "**3. Parte da definição formal afetada:**\n"
            "δ: Q × Σ → Q não é uma função bem-definida para o par (A, 'a').\n\n"
            "**4. Como corrigir:**\n"
            "Escolha apenas um destino para δ(A, a). Por exemplo, se o objetivo for exigir que 'a' leve a B "
            "antes de alcançar C via 'b', remova δ(A, a) = C.\n\n"
            "**5. Definição corrigida:**\n"
            "M = ({A, B, C}, {a,b}, δ, A, {C}) onde:\n"
            "  δ(A, a) = B,  δ(A, b) = A\n"
            "  δ(B, a) = B,  δ(B, b) = C\n"
            "  δ(C, a) = C,  δ(C, b) = C\n\n"
            "Agora cada par (estado, símbolo) possui exatamente um destino."
        ),
    },
    # --- AFD_INCOMPLETO (variante 2) ---
    {
        "familia_canonica": "erro_afd_incompleto_v2",
        "tipo_erro": "AFD_INCOMPLETO",
        "descricao_contexto": "Analise a definição do autômato M abaixo e verifique se ele satisfaz todas as condições de um AFD.",
        "estados": ["s0", "s1"],
        "alfabeto": ["x", "y"],
        "q0": "s0",
        "finais": ["s1"],
        "delta_errado": [("s0", "x", "s1"), ("s1", "x", "s1"), ("s1", "y", "s0")],
        "delta_correto": None,
        "resposta_tutor": (
            "**1. Problema identificado:**\n"
            "O autômato M está incompleto: não há transição definida para o par (s0, y).\n\n"
            "**2. Por que isso invalida o AFD:**\n"
            "A definição formal de AFD exige que δ seja uma função total sobre Q × Σ. "
            "Sem δ(s0, y), qualquer palavra iniciada por 'y' trava no estado inicial.\n\n"
            "**3. Parte da definição formal afetada:**\n"
            "Totalidade da função δ: Q × Σ → Q — o par (s0, 'y') não tem imagem em Q.\n\n"
            "**4. Como corrigir:**\n"
            "Defina δ(s0, y) apontando para um estado válido de Q (por exemplo, δ(s0, y) = s0, "
            "ou direcionando para um estado-poço caso 'y' inicial deva ser rejeitado permanentemente).\n\n"
            "**5. Definição corrigida (mantendo em s0):**\n"
            "M = ({s0, s1}, {x,y}, δ, s0, {s1}) onde:\n"
            "  δ(s0, x) = s1,  δ(s0, y) = s0\n"
            "  δ(s1, x) = s1,  δ(s1, y) = s0\n\n"
            "Agora todas as 2 × 2 = 4 transições estão definidas."
        ),
    },
    # --- SEM_ERROS (caso positivo de análise) ---
    {
        "familia_canonica": "erro_nenhum_positivo",
        "tipo_erro": "NENHUM",
        "descricao_contexto": "Um estudante pediu para você revisar o autômato M abaixo e apontar se existe algum erro estrutural na definição formal.",
        "estados": ["e0", "e1"],
        "alfabeto": ["0", "1"],
        "q0": "e0",
        "finais": ["e0"],
        "delta_errado": [("e0", "0", "e1"), ("e0", "1", "e1"), ("e1", "0", "e0"), ("e1", "1", "e0")],
        "delta_correto": None,
        "resposta_tutor": (
            "**1. Problema identificado:**\n"
            "Não há nenhum erro estrutural. O autômato M está completamente e corretamente definido.\n\n"
            "**2. Verificação das condições formais:**\n"
            "• Q = {e0, e1} é finito e não vazio ✓\n"
            "• q₀ = e0 ∈ Q ✓\n"
            "• F = {e0} ⊆ Q ✓\n"
            "• δ possui 2 × 2 = 4 transições, cobrindo todos os pares (estado, símbolo) com destino único em Q ✓\n\n"
            "**3. Linguagem reconhecida:**\n"
            "M alterna entre e0 (comprimento par) e e1 (comprimento ímpar), aceitando todas as palavras de comprimento par sobre {0,1}.\n\n"
            "**4. Conclusão:**\n"
            "Nenhuma correção necessária — o AFD é válido, determinístico e completo."
        ),
    },
]


def _gerar_analise_erros() -> List[ExemploDataset]:
    exemplos = []
    for item in _ERROS_TUTOR:
        # Montar definição do autômato errado
        linhas_def = [
            f"M = (Q, Σ, δ, q₀, F) onde:",
            f"  Q = {{{', '.join(item['estados'])}}}",
            f"  Σ = {{{', '.join(item['alfabeto'])}}}",
            f"  q₀ = {item['q0']}",
            f"  F = {{{', '.join(item['finais']) if item['finais'] else '∅'}}}",
            "  δ:",
        ]
        for (o, s, d) in item["delta_errado"]:
            linhas_def.append(f"    δ({o}, {s}) = {d}")

        pergunta = (
            f"{item['descricao_contexto']}\n\n"
            + "\n".join(linhas_def)
        )

        exemplos.append(ExemploDataset(
            categoria="analise_erros",
            familia_canonica=item["familia_canonica"],
            messages=[
                {"role": "system", "content": SYSTEM_PROMPT},
                {"role": "user", "content": pergunta},
                {"role": "assistant", "content": item["resposta_tutor"]},
            ],
            metadados={"tipo_erro": item["tipo_erro"]},
        ))
    return exemplos


# ---------------------------------------------------------------------------
# VALIDAÇÃO — exemplos positivos e negativos
# ---------------------------------------------------------------------------

def _gerar_validacao(syms, sts, familia) -> List[ExemploDataset]:
    s0, s1 = syms[0], syms[1]
    alfa = syms[:2]
    q0_st, estados, finais, delta = _build_afd_data(syms, sts, familia)
    definicao_ok = _fmt_def(estados, alfa, q0_st, finais, delta)

    desc_lang = {
        "termina_s0": f"palavras que terminam com '{s0}'",
        "termina_s1": f"palavras que terminam com '{s1}'",
        "comprimento_par": "palavras de comprimento par",
        "contem_s0s1": f"palavras contendo '{s0}{s1}'",
        "inicia_s0": f"palavras que começam com '{s0}'",
        "mult3_s0": f"palavras com número de '{s0}' múltiplo de 3",
        "sem_s1_consecutivo": f"palavras sem '{s1}' consecutivo",
        "exatamente_dois_s0": f"palavras com exatamente dois '{s0}'",
    }.get(familia, "palavras com uma propriedade")

    exemplos = []

    # Exemplo POSITIVO: estudante propõe AFD correto
    pergunta_pos = (
        f"Um estudante afirmou que o autômato M abaixo reconhece a linguagem de {desc_lang} "
        f"sobre Σ = {{{', '.join(alfa)}}}. Verifique se M está corretamente especificado "
        f"e se a afirmação do estudante é verdadeira.\n\n"
        f"{definicao_ok}"
    )

    resposta_pos = (
        f"**Verificação estrutural:**\n"
        f"• Q = {{{', '.join(estados)}}} — conjunto não vazio ✓\n"
        f"• Σ = {{{', '.join(alfa)}}} ✓\n"
        f"• q₀ = {q0_st} ∈ Q ✓\n"
        f"• F = {{{', '.join(finais)}}} ⊆ Q ✓\n"
        f"• δ tem {len(delta)} transições para {len(estados)}×{len(alfa)}={len(estados)*len(alfa)} pares — AFD completo ✓\n"
        f"• Nenhum par (estado, símbolo) com dois destinos — determinístico ✓\n\n"
        f"**Verificação da linguagem reconhecida:**\n"
        f"O autômato M reconhece a linguagem de {desc_lang}. "
        f"A afirmação do estudante está **correta**.\n\n"
        f"**Conclusão:** M é um AFD válido e bem especificado. ✓"
    )
    exemplos.append(ExemploDataset(
        categoria="validacao",
        familia_canonica=familia,
        messages=[
            {"role": "system", "content": SYSTEM_PROMPT},
            {"role": "user", "content": pergunta_pos},
            {"role": "assistant", "content": resposta_pos},
        ],
        metadados={"familia": familia, "positivo": True},
    ))

    # Exemplo NEGATIVO: estudante propõe AFD com função de transição errada (troca um destino)
    # Criar versão com transição modificada para uma linguagem diferente
    if len(delta) >= 2:
        delta_errado = list(delta)
        # Trocar o destino da primeira transição
        orig, sym, dest_original = delta_errado[0]
        # Escolher destino diferente
        outros_destinos = [e for e in estados if e != dest_original]
        if outros_destinos:
            novo_dest = outros_destinos[0]
            delta_errado[0] = (orig, sym, novo_dest)
            definicao_errada = _fmt_def(estados, alfa, q0_st, finais, delta_errado, nome="M")

            pergunta_neg = (
                f"Um estudante afirmou que o autômato M abaixo reconhece a linguagem de {desc_lang} "
                f"sobre Σ = {{{', '.join(alfa)}}}. Verifique se M está correto.\n\n"
                f"{definicao_errada}"
            )

            # Encontrar contraexemplo real de aceitação usando o motor simbólico
            spec_correto = EspecificacaoAFD(
                estados=set(estados), alfabeto=set(alfa),
                transicoes=[Transicao(o, s, d) for (o, s, d) in delta],
                estado_inicial=q0_st, estados_finais=set(finais),
            )
            spec_errado = EspecificacaoAFD(
                estados=set(estados), alfabeto=set(alfa),
                transicoes=[Transicao(o, s, d) for (o, s, d) in delta_errado],
                estado_inicial=q0_st, estados_finais=set(finais),
            )
            contraexemplo_str = None
            if validar_especificacao_afd(spec_correto).valido_como_afd and validar_especificacao_afd(spec_errado).valido_como_afd:
                afd_ok = AFD.de_especificacao(spec_correto)
                afd_err = AFD.de_especificacao(spec_errado)
                # Busca BFS por palavra curta com aceitação distinta
                candidatas = ["", s0, s1]
                for l in range(2, 5):
                    for prev in list(candidatas):
                        if len(prev) == l - 1:
                            candidatas.append(prev + s0)
                            candidatas.append(prev + s1)
                for w in candidatas:
                    r_ok = afd_ok.simular(w).aceita
                    r_err = afd_err.simular(w).aceita
                    if r_ok != r_err:
                        w_exib = f"'{w}'" if w else "ε"
                        st_ok = "aceita" if r_ok else "rejeita"
                        st_err = "aceita" if r_err else "rejeita"
                        contraexemplo_str = (
                            f"**Contraexemplo:** para a palavra {w_exib}, M {st_err}, "
                            f"quando deveria {st_ok.replace('aceita', 'aceitar').replace('rejeita', 'rejeitar')}.\n"
                            f"Especificamente, na definição proposta δ({orig}, {sym}) = {novo_dest}, "
                            f"enquanto no AFD correto δ({orig}, {sym}) = {dest_original}."
                        )
                        break

            if contraexemplo_str is None:
                contraexemplo_str = (
                    f"**Divergência na transição:** M define δ({orig}, {sym}) = {novo_dest}, "
                    f"enquanto o AFD correto definiria δ({orig}, {sym}) = {dest_original}."
                )

            resposta_neg = (
                f"**Verificação estrutural:**\n"
                f"• M é estruturalmente válido como AFD: Q não vazio, q₀ ∈ Q, F ⊆ Q, δ completa e determinística.\n\n"
                f"**Verificação da linguagem reconhecida:**\n"
                f"A afirmação do estudante está **incorreta**. Embora M seja um AFD válido, "
                f"ele **não** reconhece a linguagem de {desc_lang}.\n\n"
                f"{contraexemplo_str}\n\n"
                f"**Conclusão:** M é um AFD formalmente válido, mas a função de transição "
                f"está incorreta para reconhecer {desc_lang}. O estudante deve revisar a construção de δ. ✗"
            )
            exemplos.append(ExemploDataset(
                categoria="validacao",
                familia_canonica=familia,
                messages=[
                    {"role": "system", "content": SYSTEM_PROMPT},
                    {"role": "user", "content": pergunta_neg},
                    {"role": "assistant", "content": resposta_neg},
                ],
                metadados={"familia": familia, "positivo": False},
            ))

    return exemplos


# ---------------------------------------------------------------------------
# GERADOR PRINCIPAL
# ---------------------------------------------------------------------------

def gerar_dataset_v3_corrigido(semente: int = 42) -> List[ExemploDataset]:
    """Gera todos os exemplos do dataset V3 corrigido."""
    random.seed(semente)
    todos: List[ExemploDataset] = []

    # 1. Fundamentos
    todos.extend(_gerar_fundamentos())

    # 2. Categorias por família e variante de alfabeto
    alpha_vars = _alpha_variants()

    for familia in FAMILIAS:
        for (syms, sts) in alpha_vars[:3]:  # 3 variantes de alfabeto por família
            q0_st, estados, finais, delta = _build_afd_data(syms, sts, familia)
            todos.extend(_gerar_interpretacao(syms, sts, familia, q0_st, estados, finais, delta))
            todos.extend(_gerar_construcao(syms, sts, familia))
            todos.extend(_gerar_simulacao(syms, sts, familia))
            todos.extend(_gerar_validacao(syms, sts, familia))

    # 3. Análise de erros (erros estruturais fixos, independentes de alfabeto)
    todos.extend(_gerar_analise_erros())

    # 4. Deduplicação por hash de conteúdo
    vistos = set()
    unicos = []
    for ex in todos:
        h = hashlib.sha256(json.dumps(ex.messages, sort_keys=True, ensure_ascii=False).encode()).hexdigest()
        if h not in vistos:
            vistos.add(h)
            unicos.append(ex)

    return unicos
