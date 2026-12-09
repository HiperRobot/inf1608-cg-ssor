# Resumo do enunciado

> Resumo da equipe. A referência oficial é o PDF do professor: [enunciado-oficial.pdf](enunciado-oficial.pdf).
> Em caso de divergência, vale o PDF.

## Problema

Resolver `Ax = b`, com `A` de dimensão `n × n` definida por (índices a partir de 0):

- `A(i, i) = i + 1`
- `A(i, i+1) = A(i+1, i) = 0.5`
- `A(i, i+2) = A(i+2, i) = 0.5`
- `A(i, 2i) = A(2i, i) = 0.5`

para todo `i` que gera uma entrada válida da matriz. A solução exata é `xₑ = (1, …, 1)`.
Fazemos `b = A·xₑ` e partimos de `x₀ = 0`.

## O que deve ser implementado

- Matriz armazenando **apenas os não nulos**, com o índice de coluna de cada elemento.
  O professor sugere "vetor de vetores" (um vetor por linha); usamos CSR, equivalente e mais
  compacto (ver [decisoes-tecnicas.md](decisoes-tecnicas.md)).
- Multiplicação matriz-vetor que percorre somente os não nulos.
- Gradientes Conjugados com pré-condicionador SSOR:
  `A = L + D + U`, `M = (D + wL) D⁻¹ (D + wU)`, com `w ≥ 1.0`
  (`w = 1` corresponde ao pré-condicionador de Gauss-Seidel simétrico).

## Experimentos pedidos

Para `n = 100, 1000, 10000, 100000` e `w ∈ [1.0, 2.0]`:

- número de iterações e tempo até convergir;
- em **toda iteração k, incluindo k = 0**: `‖b − A xₖ‖₂` e `‖xₖ − xₑ‖₂`;
- gráficos dessas duas normas em função de k, comparando os valores de `w`;
- informar critério de parada, tolerância e limite de iterações, **iguais em todas as comparações**.

## Perguntas que o relatório deve responder

1. **Pré-condicionamento:** como as configurações (valores de `w`) afetam iterações e tempo
   para cada `n`? Qual o efeito do sobre-relaxamento?
2. **Custo computacional:** qual o custo em função de `n`? Separar o custo **por iteração** do
   custo **total**, considerando o nnz, o custo de aplicar o pré-condicionador e o número de
   iterações. O observado bate com o teórico?
3. **Memória:** comparar a representação esparsa com a densa para cada `n`, em bytes,
   explicitando valores, índices, estruturas auxiliares e o tamanho dos tipos usados.
   A partir de que `n` a densa fica impraticável na máquina usada? (Só estimar; não alocar.)

## Pontos a confirmar com o professor

- [ ] Formato e canal de entrega (PDF + link do repositório? zip?).
- [ ] Prazo e se há apresentação.

Linguagem: neste trabalho a linguagem é livre (C era obrigatório só nos labs). O projeto é
100% Python.
