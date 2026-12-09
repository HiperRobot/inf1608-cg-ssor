# Decisões técnicas

Registro das escolhas de implementação e das armadilhas do enunciado. Toda decisão que afete
os resultados deve ser anotada aqui e citada no relatório.

## 1. Construção da matriz: colisões de índices

As quatro regras se sobrepõem em algumas posições e são **atribuições, não somas**:

| Caso | O que acontece | Decisão |
|------|----------------|---------|
| `i = 0` na regra `A(i, 2i)` | `2i = 0 = i`, cairia na diagonal `A(0,0)` | Ignorar: a regra só vale para `2i ≠ i`. A diagonal continua `A(0,0) = 1`. |
| `i = 1` na regra `A(i, 2i)` | `(1, 2)` já foi definida pela regra `i+1` | Mesmo valor 0.5, guardado uma vez só. |
| `i = 2` na regra `A(i, 2i)` | `(2, 4)` já foi definida pela regra `i+2` | Idem. |

Consequência: o nnz **não** é a soma ingênua das diagonais, e por isso o calculamos a partir
da matriz construída (`nnz(A)`).

## 2. A matriz é SPD, mas **não** é estritamente diagonal dominante

Na linha 0, `|A(0,0)| = 1` e `|A(0,1)| + |A(0,2)| = 1`, ou seja, a dominância é só fraca.
Nas demais linhas a dominância é estrita (diagonal `i+1` contra no máximo 6 vizinhos de 0.5).
A matriz é simétrica, tem diagonal positiva, é irredutível e é fracamente dominante com
dominância estrita em ao menos uma linha. Pelo teorema de Gershgorin (versão para matrizes
irredutíveis), ela é **definida positiva**, o que garante a convergência do CG.

## 3. Representação esparsa: CSR

O professor sugere um vetor de vetores, com cada linha guardando pares (coluna, valor). Usamos
CSR (Compressed Sparse Row), que tem a mesma ideia, mas com as linhas concatenadas:

- `data`    → `float64`, nnz elementos (8 bytes cada)
- `indices` → `int32`,   nnz elementos (4 bytes cada), coluna de cada valor, ordenada por linha
- `indptr`  → `int32`,   n+1 elementos (4 bytes cada), início de cada linha em `data`/`indices`

Por que não seguir ao pé da letra o vetor de vetores (todo o projeto é em Python):

- Em Python, uma lista de listas de tuplas `(coluna, valor)` custa mais de 100 bytes por elemento
  (objetos `tuple`, `int` e `float`, cada um com cabeçalho próprio), contra 12 bytes no CSR com NumPy.
- Para o relatório vale comentar que, mesmo numa linguagem compilada, o par (coluna, valor) costuma
  ocupar 16 bytes, e não 12, por causa do alinhamento de memória. O CSR evita isso guardando valores e
  índices em arrays separados.

## 4. Pré-condicionador SSOR

`M = (D + wL) D⁻¹ (D + wU)`. Nunca formamos `M` nem `M⁻¹`. Para calcular `z = M⁻¹ r`:

1. `(D + wL) y = r` → substituição para frente (linha 0 → n−1)
2. `u = D y`
3. `(D + wU) z = u` → substituição para trás (linha n−1 → 0)

Cada passo percorre os não nulos uma vez, logo custa **O(nnz) = O(n)**.

**Sobre `w = 2`:** a forma clássica do SSOR tem o fator `1/(w(2−w))`, que explode em `w = 2`.
A forma do enunciado não tem esse fator, e isso não faz diferença para o CG: multiplicar `M`
por uma constante não altera as iterações. Como `D + wL` é sempre não singular (`D > 0`),
`M = (D + wL) D⁻¹ (D + wL)ᵀ` é SPD para qualquer `w`, inclusive `w = 2`.

## 5. Critério de parada e limite de iterações

- Parada: `‖rₖ‖₂ / ‖b‖₂ < 1e-8`, usando o resíduo atualizado pela recorrência do CG.
- Limite: `k_max = 10000` para todas as configurações. Se for atingido, a configuração é
  registrada como **não convergente**.
  - Descartamos `k_max = 10n`, sugerido pelo ChatGPT: daria 1 milhão de iterações para n = 100000 e
    tornaria as comparações entre `n` diferentes desiguais.

## 6. Medição de tempo e histórico (duas execuções por configuração)

O enunciado pede `‖b − A xₖ‖₂` (o resíduo **verdadeiro**) e `‖xₖ − xₑ‖₂` em toda iteração.
Calcular o resíduo verdadeiro custa uma multiplicação A·x extra por iteração, o que distorceria
o tempo. Por isso, cada configuração roda duas vezes:

1. **Execução cronometrada:** sem registro de histórico; mede o tempo total e o número de iterações.
   Repetimos algumas vezes e reportamos a mediana.
2. **Execução instrumentada:** registra o resíduo verdadeiro e o erro a cada iteração (inclusive k = 0)
   para os gráficos. O número de iterações tem de ser igual ao da execução cronometrada.

Antes de cronometrar, fazemos uma chamada de aquecimento para que a compilação JIT do numba
não entre no tempo medido.

## 7. Referência sem pré-condicionador

Além de `w ∈ {1.0, 1.1, …, 2.0}`, rodamos o CG puro (`M = I`) para quantificar o ganho do
pré-condicionamento, que é a primeira pergunta do relatório.

## 8. Memória: densa versus esparsa

- Densa: `8 n²` bytes (float64). Não alocamos; só estimamos.
- Esparsa (CSR): `8·nnz + 4·nnz + 4·(n+1)` bytes, mais o cabeçalho dos arrays NumPy (constante).
- Máquina de referência: ~15,6 GB de RAM. Limite físico da densa: `8n² ≤ 15,6e9` → n ≈ 44 000.
  Na prática é menor, por causa do SO e dos vetores do CG. Reavaliar com a máquina usada nos experimentos finais.

## 9. O critério de parada controla o resíduo, não o erro

‖eₖ‖₂ ≤ ‖rₖ‖₂ / λ_min(A), com λ_min ≈ 0,737 para todo n. Como ‖b‖₂ cresce como n^1,5
(≈ 1,8·10⁷ em n = 100000), a tolerância relativa 10⁻⁸ aceita erro de até ~0,25 em n = 100000.
Observado: 3·10⁻² (SSOR w = 1, 2 iterações). Mantivemos o critério, porque o enunciado pede o mesmo critério
em todas as comparações, e discutimos o efeito no relatório (§5.1).

## 10. Cronometragem

Mediana de pelo menos 7 execuções, repetindo até somar 1 s por configuração (`src/experimentos.py`). Com 3
repetições, o ruído do notebook (turbo/energia) chegava a 2,5× entre configurações com o mesmo número de iterações.
