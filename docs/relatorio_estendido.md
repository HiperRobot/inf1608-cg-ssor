# Gradientes Conjugados com pré-condicionador SSOR em sistemas esparsos

**INF1608 – Análise Numérica — PUC-Rio**<br>
Thiago Henriques · Francisco Fleury · Lucas Erbisti

> **Versão estendida, de apoio — não é o relatório entregue.** O relatório oficial, no template do curso, é
> `docs/relatorio_INF1608.pdf` (gerado por `tools/gerar_relatorio.py`). Todos os números vêm de `resultados/` e todas as figuras de `graficos/`,
> gerados por `python -m src.experimentos`, `python -m src.graficos` e `python -m src.analise_espectral`.

## 1. Introdução

Sistemas lineares `Ax = b` grandes e esparsos aparecem na discretização de praticamente todo problema de
engenharia. A Eliminação de Gauss custa O(n³) operações e O(n²) de memória, o que é inviável quando
n chega às centenas de milhares. O método dos Gradientes Conjugados (CG) é iterativo e, em cada
iteração, usa apenas um produto matriz-vetor, produtos escalares e combinações lineares de vetores.
Se o produto matriz-vetor processa só os elementos não nulos, cada iteração custa O(nnz) e o total
custa O(k·nnz), em que k é o número de iterações.

O objetivo deste trabalho é implementar o CG com pré-condicionador SSOR,
`M = (D + wL) D⁻¹ (D + wU)`, sobre uma representação esparsa da matriz e medir, para
n ∈ {100, 1000, 10000, 100000} e w ∈ [1.0, 2.0]:
- o efeito do pré-condicionamento e do sobre-relaxamento no número de iterações e no tempo;
- o custo computacional em função de n;
- a economia de memória em relação à matriz densa.

## 2. Fundamentação teórica

### 2.1 A matriz do problema

`A` é n×n, com índices a partir de 0: `A(i,i) = i+1` e `A(i,i+1) = A(i,i+2) = A(i,2i) = 0.5`,
além dos simétricos. A solução exata é `xₑ = (1, …, 1)`, e fazemos `b = A·xₑ`.

As regras se sobrepõem em três posições, e as tratamos como **atribuições, não somas**:
- com i = 0, a regra `2i` cairia na própria diagonal e é ignorada;
- com i = 1, `(1,2)` já vem da regra `i+1`;
- com i = 2, `(2,4)` já vem da regra `i+2`.

Com isso, `nnz(A) = 6n − 12` (verificado para todos os n testados).

**A matriz é simétrica e definida positiva (SPD)**, que é a condição para o CG convergir. Ela é
simétrica por construção e tem diagonal positiva. A dominância diagonal é estrita em todas as linhas
menos a linha 0, onde |1| = 0.5 + 0.5. Uma matriz irredutível e fracamente diagonal dominante, com
dominância estrita em pelo menos uma linha, é não singular (Gershgorin para matrizes irredutíveis).
Somando simetria e diagonal positiva, ela é SPD. Numericamente, λ<sub>min</sub>(A) ≈ 0,737 para todo n e
λ<sub>max</sub>(A) ≈ n, logo **κ(A) ≈ 1,36·n** (Tabela 3).

### 2.2 Gradientes Conjugados pré-condicionado

Para A SPD, o CG minimiza a norma-A do erro no subespaço de Krylov e satisfaz

‖eₖ‖<sub>A</sub> ≤ 2 · ((√κ − 1)/(√κ + 1))ᵏ · ‖e₀‖<sub>A</sub>,

ou seja, o número de iterações para atingir uma tolerância ε cresce como O(√κ · log(1/ε)).
Pré-condicionar significa resolver o sistema equivalente M⁻¹Ax = M⁻¹b, com M SPD, "parecida" com A
e fácil de inverter. A convergência passa a depender de κ(M⁻¹A) e de como os autovalores de M⁻¹A se
agrupam.

### 2.3 SSOR

Com A = L + D + U (estritamente inferior, diagonal e estritamente superior),

M = (D + wL) D⁻¹ (D + wU) = (D + wL) D⁻¹ (D + wL)ᵀ.

Com w = 1 obtemos o pré-condicionador de Gauss-Seidel simétrico; com w > 1, o sobre-relaxado. Como
D > 0, `D + wL` é sempre não singular e M é SPD para qualquer w, inclusive w = 2. A forma clássica do
SSOR tem ainda o fator 1/(w(2−w)), que explode em w = 2. Omiti-lo não muda nada no CG, porque
multiplicar M por uma constante não altera as iterações.

Uma identidade útil para a análise:

M − A = (w − 1)(L + U) + w² L D⁻¹ U.   (1)

## 3. Implementação

Todo o código está em Python 3, com NumPy e numba (compilação JIT dos laços sobre a matriz).

### 3.1 Representação esparsa (CSR)

O enunciado sugere um vetor de vetores, em que cada linha guarda pares (coluna, valor). Usamos a mesma
ideia, mas com as linhas concatenadas, no formato **CSR** (*Compressed Sparse Row*):

| array | tipo | tamanho | conteúdo |
|---|---|---|---|
| `data` | float64 (8 B) | nnz | valores não nulos, linha a linha |
| `indices` | int32 (4 B) | nnz | coluna de cada valor, em ordem crescente dentro da linha |
| `indptr` | int32 (4 B) | n + 1 | a linha i ocupa as posições `indptr[i] … indptr[i+1]−1` |

Para acessar o elemento (i, j), basta uma busca binária em `indices[indptr[i]:indptr[i+1]]`. No produto
matriz-vetor essa busca não é necessária: percorremos a linha e acumulamos `data[k]·x[indices[k]]`.
Como as colunas estão ordenadas, cada linha se divide naturalmente em L (colunas < i), D (coluna = i)
e U (colunas > i). Guardamos a posição da diagonal de cada linha, o que torna o SSOR direto de implementar.

Em Python, uma lista de listas de tuplas custaria cerca de 116 bytes por não nulo: tupla de 56 B,
`float` de 24 B, `int` de 28 B e ponteiro de 8 B na lista. Em CSR com NumPy o custo é exatamente
12 bytes por não nulo, mais 4 bytes por linha.

### 3.2 Produto matriz-vetor

```
para i = 0 … n−1:
    y[i] = 0
    para k = indptr[i] … indptr[i+1]−1:
        y[i] += data[k] · x[indices[k]]
```

O custo é nnz multiplicações e somas, ou seja, O(n) para esta matriz.

### 3.3 Aplicação do SSOR (z = M⁻¹r)

Nunca formamos M nem M⁻¹. Resolvemos dois sistemas triangulares esparsos:

```
1. (D + wL) y = r   →  para i = 0 … n−1:    y_i = (r_i − w Σ_{j<i} a_ij y_j) / a_ii
2. (D + wU) z = D y →  para i = n−1 … 0:    z_i = (a_ii y_i − w Σ_{j>i} a_ij z_j) / a_ii
```

A substituição para frente percorre L e D; a para trás, U e D. Juntas, tocam cada não nulo uma vez e
cada diagonal duas vezes, então o custo é O(nnz + n) = O(n), comparável a um produto matriz-vetor.

### 3.4 CG pré-condicionado

```
x₀ = 0;  r₀ = b;  z₀ = M⁻¹r₀;  p₀ = z₀
para k = 0, 1, …, k_max − 1:
    αₖ = (rₖᵀzₖ) / (pₖᵀ A pₖ)
    xₖ₊₁ = xₖ + αₖ pₖ ;   rₖ₊₁ = rₖ − αₖ A pₖ
    se ‖rₖ₊₁‖₂ / ‖b‖₂ < tol:  pare
    zₖ₊₁ = M⁻¹ rₖ₊₁
    βₖ = (rₖ₊₁ᵀ zₖ₊₁) / (rₖᵀ zₖ) ;   pₖ₊₁ = zₖ₊₁ + βₖ pₖ
```

Cada iteração faz 1 produto A·p, 1 aplicação de M⁻¹, 2 produtos escalares, 1 norma e 3 combinações
lineares de vetores. Com M = I temos o CG sem pré-condicionador, usado como referência.

### 3.5 Critério de parada e protocolo de medição

| parâmetro | valor (igual em todas as configurações) |
|---|---|
| estimativa inicial | x₀ = 0 |
| critério de parada | resíduo relativo ‖rₖ‖₂ / ‖b‖₂ < tol, com rₖ da recorrência do CG |
| tolerância | tol = 10⁻⁸ |
| limite de iterações | k<sub>max</sub> = 10 000 (nenhuma configuração chegou perto) |

Cada configuração (n, w) roda duas vezes:
1. **Execução cronometrada:** sem registrar histórico. Repetimos pelo menos 7 vezes, até somar 1 s, e
   reportamos a mediana. Uma chamada de aquecimento antes de tudo tira a compilação JIT do tempo medido.
2. **Execução instrumentada:** registra, desde k = 0, a norma do resíduo **verdadeiro** ‖b − A xₖ‖₂ e
   a norma do erro ‖xₖ − xₑ‖₂. Ela custa um produto A·x extra por iteração e por isso não é
   cronometrada. O código verifica que as duas execuções fazem o mesmo número de iterações.

A matriz é construída fora da medição; o tempo de construção aparece à parte (Tabela 4).

## 4. Experimentos computacionais

### 4.1 Ambiente

| item | valor |
|---|---|
| CPU | Intel Core i7-10610U @ 1,80 GHz (4 núcleos, 8 threads; o código usa 1) |
| RAM | 16,8 GB |
| SO | Windows 11 Enterprise (10.0.26100) |
| Software | Python 3.14.3, NumPy 2.5.4, numba 0.68.1, matplotlib 3.11.2 |

### 4.2 Configurações

n ∈ {100, 1000, 10000, 100000} × {CG sem pré-condicionador, SSOR com w = 1.0, 1.1, …, 2.0}, num total
de 48 configurações. **Todas convergiram.**

### 4.3 Iterações

**Tabela 1 — iterações até convergir.**

| w | n = 100 | n = 1000 | n = 10000 | n = 100000 |
|---|---:|---:|---:|---:|
| sem pré-cond. | 54 | 159 | 440 | 1139 |
| 1.0 | **5** | **4** | **3** | **2** |
| 1.1 | 6 | 5 | 4 | 4 |
| 1.2 | 6 | 5 | 5 | 4 |
| 1.3 | 7 | 6 | 5 | 4 |
| 1.4 | 7 | 6 | 5 | 4 |
| 1.5 | 8 | 7 | 6 | 4 |
| 1.6 | 8 | 7 | 6 | 5 |
| 1.7 | 8 | 8 | 6 | 5 |
| 1.8 | 9 | 8 | 6 | 6 |
| 1.9 | 9 | 8 | 6 | 6 |
| 2.0 | 10 | 8 | 8 | 6 |

![Iterações em função de w](../graficos/iteracoes_vs_w.png)

### 4.4 Tempo

**Tabela 2 — tempo total até convergir (ms, mediana).**

| w | n = 100 | n = 1000 | n = 10000 | n = 100000 |
|---|---:|---:|---:|---:|
| sem pré-cond. | 2,53 | 28,6 | 147,9 | 3649 |
| 1.0 | **0,29** | **0,67** | **2,35** | **15,2** |
| 1.5 | 0,47 | 1,10 | 4,25 | 25,8 |
| 2.0 | 0,58 | 1,09 | 5,33 | 44,7 |

A tabela completa, com todos os w, o tempo por iteração e o erro final, está em `resultados/tabelas.md`.

### 4.5 Convergência do resíduo e do erro

As figuras abaixo mostram ‖b − A xₖ‖₂ e ‖xₖ − xₑ‖₂ (eixo y em escala log) desde k = 0, uma curva por w.
A linha pontilhada marca o resíduo absoluto correspondente à tolerância (10⁻⁸·‖b‖₂).

![Resíduo por iteração](../graficos/residuo_por_w.png)

![Erro por iteração](../graficos/erro_por_w.png)

Comparação com o CG sem pré-condicionador (eixo x em escala log, para caber as 1139 iterações de n = 100000):

![CG sem pré-condicionador versus SSOR](../graficos/comparacao_sem_precond.png)

## 5. Análise dos resultados

### 5.1 Efeito do pré-condicionamento e do sobre-relaxamento

**O pré-condicionamento SSOR é decisivo.** Sem ele, o CG precisa de 54 a 1139 iterações. Com SSOR,
precisa de 2 a 10, em qualquer n. Em n = 100000, o tempo cai de 3,65 s para 15 ms, um ganho de
**240×**. Os gráficos de resíduo e de erro mostram a mesma coisa: com SSOR, ambos caem várias
ordens de grandeza já na primeira iteração.

**Neste problema, o sobre-relaxamento piora a convergência.** Em todos os n, o número de iterações
cresce de forma monotônica com w, e w = 1.0 (Gauss-Seidel simétrico) é o melhor. Em n = 100000, w = 2.0
precisa de 3× mais iterações e quase 3× mais tempo que w = 1.0. O tempo por iteração praticamente não
depende de w (o custo do SSOR é o mesmo para qualquer w), então o tempo total segue o número de iterações.

A análise espectral (`src/analise_espectral.py`, n = 100, 1000 e 2000) explica o fenômeno:

**Tabela 3 — espectro de M⁻¹A (idêntico, até 4 casas, para n = 100, 1000 e 2000).**

| w | λ<sub>min</sub> | λ<sub>max</sub> | κ(M⁻¹A) | autovalores com \|λ−1\| > 10⁻² |
|---|---:|---:|---:|---:|
| sem pré-cond. (κ(A)) | 0,737 | ≈ n | ≈ 1,36·n | — |
| 1.0 | 0,810 | 1,000 | **1,23** | **7** |
| 1.5 | 0,660 | 1,171 | 1,77 | — |
| 2.0 | 0,515 | 1,476 | 2,86 | 67 (n=100), 94 (n=1000 e 2000) |

1. **κ(M⁻¹A) cresce monotonamente com w e não depende de n.** Pela identidade (1), com w = 1 a
   diferença M − A é só L D⁻¹ U, cujos termos valem cerca de 0,25/a<sub>jj</sub> e somem nas linhas de índice
   alto, onde a diagonal i+1 é grande. Com w > 1 aparece o termo (w−1)(L+U), de tamanho 0,5(w−1) em
   **toda** a matriz, que afasta M de A. O w ótimo do SOR como método iterativo estacionário
   (w<sub>opt</sub> = 2/(1+√(1−ρ<sub>J</sub>²))) não vale para o SSOR usado como pré-condicionador do CG, e para matrizes
   fortemente diagonal dominantes como esta o melhor é w ≈ 1.
2. **Agrupamento dos autovalores.** Com w = 1, só 7 dos n autovalores de M⁻¹A ficam fora de
   [0,99; 1,01], para qualquer n. Os demais estão praticamente em 1. Como o CG "elimina" um grupo de
   autovalores por iteração, poucas iterações bastam. Com w = 2 são dezenas de autovalores espalhados.
3. **Por que as iterações caem quando n cresce (com SSOR).** Nossa hipótese, coerente com os dados: os
   poucos autovalores fora do agrupamento estão ligados às primeiras linhas, onde a diagonal é pequena,
   e o peso dessas componentes em b não cresce com n. Já ‖b‖₂ cresce como n<sup>1,5</sup>. Como a tolerância é
   relativa a ‖b‖₂, as componentes difíceis ficam proporcionalmente menores e são aceitas mais cedo.
   Isso também explica o erro final maior em n grande, discutido logo abaixo.
4. **Sem pré-condicionador**, κ(A) ≈ 1,36·n, e a teoria prevê iterações crescendo como √κ ∝ √n
   (fator √10 ≈ 3,2 a cada década). Observamos fatores 2,9, 2,8 e 2,6. A cota teórica
   (√κ/2)·ln(2/ε) ≈ 3500 iterações para n = 100000 é pessimista diante das 1139 observadas, como é comum.

**Resíduo × erro.** O critério de parada controla o resíduo, não o erro. Vale ‖eₖ‖₂ ≤ ‖rₖ‖₂ / λ<sub>min</sub>(A),
com λ<sub>min</sub> ≈ 0,737. Com ‖b‖₂ ≈ 1,8·10⁷ em n = 100000, o critério aceita ‖r‖₂ até 0,18, ou seja, erro
de até cerca de 0,25. Observamos erro final de 3·10⁻² com SSOR w = 1 (que para "assim que pode", em 2
iterações) e 4·10⁻³ sem pré-condicionador. Por isso o erro final não é comparável entre configurações:
quem converge em menos passos pode terminar mais perto do limite da tolerância. Se a precisão em x fosse
o objetivo, bastaria uma tolerância menor. Com w = 1, cada iteração extra reduz o resíduo em 1 a 2
ordens de grandeza (ver gráficos), a um custo de cerca de 7 ms em n = 100000.

### 5.2 Custo computacional

**Tabela 4 — custo medido de cada operação (µs, mediana).**

| n | nnz | A·x | SSOR (M⁻¹r) | produto escalar | construção da matriz |
|---:|---:|---:|---:|---:|---:|
| 100 | 588 | 7,5 | 13,5 | 12,4 | 304 |
| 1000 | 5988 | 37,4 | 48,8 | 13,5 | 1771 |
| 10000 | 59988 | 293 | 428 | 13,2 | 18 928 |
| 100000 | 599988 | 2519 | 3626 | 126 | 206 669 |

![Custo por operação e tempo total versus n](../graficos/custo_vs_n.png)

**Custo por iteração.** Uma iteração do CG com SSOR faz:
- 1 produto A·p, com custo nnz ≈ 6n;
- 1 aplicação do SSOR, com custo ≈ nnz + 2n, comparável a um produto A·x;
- O(n) em produtos escalares e combinações lineares.

Isso dá **O(nnz) = O(n)**. As medições confirmam:
- **A·x e SSOR crescem cerca de 8,5× por década de n** (de 10⁴ para 10⁵), em linha com a referência
  O(n) no gráfico. O SSOR custa cerca de 1,4× um produto A·x, como previsto: as duas varreduras tocam
  todos os não nulos e cada diagonal duas vezes, e a dependência sequencial entre linhas impede alguns
  ganhos de pipeline.
- **Com n pequeno, as curvas ficam achatadas** porque domina o custo fixo de chamar a função a partir do
  Python (~5 a 15 µs). Um produto escalar, por exemplo, custa o mesmo para n = 100 e n = 10000.
- **Tempo por iteração do CG sem pré-condicionador:** 0,047, 0,18, 0,34 e 3,2 ms, ou seja, cerca de
  9,5× de 10⁴ para 10⁵. Com SSOR, cerca de 7 ms por iteração em n = 100000, coerente com
  A·x + SSOR + operações vetoriais ≈ 2,5 + 3,6 + ~1 ms.

**Custo total = (custo por iteração) × (número de iterações):**

| método | iterações k(n) | custo total teórico | crescimento observado de 10⁴ para 10⁵ |
|---|---|---|---|
| CG sem pré-condicionador | O(√κ) = O(√n) | **O(n<sup>1,5</sup>)** | 24,7× (≈ 10<sup>1,39</sup>) |
| CG + SSOR (w = 1) | O(1) (2 a 5, caindo) | **O(n)** | 6,5× (as iterações caíram de 3 para 2) |

O comportamento observado bate com o custo teórico. Para comparação, a Eliminação de Gauss densa em
n = 100000 exigiria ~(2/3)n³ ≈ 6,7·10¹⁴ operações (horas de processamento) e 80 GB só para guardar a
matriz. Já o CG + SSOR esparso resolve o sistema em 15 ms. A construção da matriz (0,2 s em
n = 100000, também O(n)) chega a custar mais que a própria solução.

### 5.3 Memória: esparsa × densa

**Tabela 5 — memória da matriz (float64 = 8 B; int32 = 4 B).**

| n | nnz | valores | índices | ponteiros de linha | **esparsa (CSR)** | **densa (8n²)** | densa / esparsa |
|---:|---:|---:|---:|---:|---:|---:|---:|
| 100 | 588 | 4,7 KB | 2,4 KB | 404 B | **7,5 KB** | **80 KB** | 11× |
| 1000 | 5988 | 47,9 KB | 24,0 KB | 4,0 KB | **75,9 KB** | **8 MB** | 105× |
| 10000 | 59988 | 480 KB | 240 KB | 40 KB | **760 KB** | **800 MB** | 1053× |
| 100000 | 599988 | 4,8 MB | 2,4 MB | 400 KB | **7,6 MB** | **80 GB** | 10 527× |

Fórmula: esparsa = 8·nnz (valores) + 4·nnz (índices) + 4·(n+1) (ponteiros) = 12·nnz + 4(n+1) bytes.
Cada array NumPy acrescenta um cabeçalho constante de cerca de 100 B, desprezível. A esparsa cresce
como O(n) e a densa como O(n²). Com nnz ≈ 6n, a razão é 8n² / (76n) ≈ n/9,5, ou seja, multiplica por 10
a cada década.

Os vetores de trabalho do CG também contam: x, r, z, p, A·p, b e o auxiliar do SSOR somam cerca de 7
vetores × 8n bytes, ou 5,6 MB em n = 100000, da mesma ordem que a própria matriz esparsa.

![Memória esparsa versus densa](../graficos/memoria_vs_n.png)

**Quando a densa fica impraticável.** A máquina tem 16,8 GB de RAM. Só para guardar a matriz densa
(8n² ≤ 16,8·10⁹), o limite seria n ≈ 45 800. Na prática, descontando o SO e os demais processos
(cerca de 4 a 6 GB) e o espaço de trabalho, o limite fica em **n ≈ 35 000 a 40 000**. Para n = 100000,
a densa (80 GB) é inviável nesta máquina, enquanto a esparsa ocupa 7,6 MB. Mesmo antes do limite de
memória, a densa já é impraticável em tempo: com n = 40 000, cada produto matriz-vetor denso custaria
1,6·10⁹ operações.

## 6. Conclusão

- O CG com pré-condicionador SSOR sobre matriz em CSR resolve o sistema com n = 100000 em **15 ms e 2
  iterações**. Sem pré-condicionador, são 3,6 s e 1139 iterações.
- **Melhor configuração: w = 1.0 (Gauss-Seidel simétrico)**, para todos os n. O sobre-relaxamento
  (w > 1) aumenta κ(M⁻¹A) de 1,23 para até 2,86 e dispersa os autovalores, o que aumenta o número de
  iterações. A intuição de que "w > 1 acelera" vale para o SOR estacionário em outras classes de matriz,
  mas não para esta matriz fortemente diagonal dominante usada como pré-condicionador do CG.
- O custo por iteração é O(nnz) = O(n). O custo total é O(n<sup>1,5</sup>) sem pré-condicionador e O(n) com
  SSOR, e as medições confirmam essas previsões.
- A representação esparsa usa 12 bytes por não nulo. Em n = 100000 isso dá 7,6 MB, contra 80 GB da
  densa (10 000× menos). Nesta máquina, a densa deixa de caber na memória por volta de n ≈ 40 000.

**Limitações e melhorias possíveis:**
1. O critério de parada relativo a ‖b‖ permite erro absoluto crescente com n. Um critério ligado ao erro
   (ou uma tolerância adaptativa) daria precisão uniforme.
2. As varreduras do SSOR são sequenciais e não paralelizam diretamente. Reordenações (por exemplo,
   coloração multicolor) permitiriam paralelismo.
3. Os tempos foram medidos num notebook, sujeito a variações de frequência da CPU. Por isso usamos a
   mediana de várias repetições.
4. A análise espectral foi feita com matrizes densas até n = 2000. Os resultados idênticos para
   n = 100, 1000 e 2000 sugerem que valem para n maior, o que é coerente com as iterações observadas.

## Referências

1. Y. Saad. *Iterative Methods for Sparse Linear Systems*, 2ª ed. SIAM, 2003.
2. J. R. Shewchuk. *An Introduction to the Conjugate Gradient Method Without the Agonizing Pain*. Carnegie Mellon University, 1994.
3. G. H. Golub, C. F. Van Loan. *Matrix Computations*, 4ª ed. Johns Hopkins University Press, 2013.
4. L. Q. Campagnolo. *INF1608 – Projeto: Resolução de Sistemas Esparsos* (enunciado). PUC-Rio.
