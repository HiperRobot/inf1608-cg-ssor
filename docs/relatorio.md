# Relatório — Gradientes Conjugados com pré-condicionador SSOR em sistemas esparsos

**INF1608 – Análise Numérica — PUC-Rio**
Thiago Henriques · Francisco Fleury · Lucas Erbisti

> Rascunho. Cada seção indica o que precisa conter. Substituam os itens marcados com TODO.

## 1. Introdução

TODO: contexto (sistemas esparsos em engenharia), objetivo do trabalho e por que usar CG
(custo O(k·nnz) contra O(n³) da Eliminação de Gauss).

## 2. Fundamentação teórica

- 2.1 Sistemas esparsos e armazenamento CSR
- 2.2 Método dos Gradientes Conjugados (requer A SPD; ver decisoes-tecnicas §2)
- 2.3 Pré-condicionamento: M⁻¹Ax = M⁻¹b
- 2.4 SSOR e sobre-relaxamento: M = (D + wL) D⁻¹ (D + wU)

## 3. Implementação

- 3.1 Construção da matriz e tratamento das colisões de índices
- 3.2 Multiplicação matriz-vetor esparsa
- 3.3 CG pré-condicionado (pseudocódigo)
- 3.4 Aplicação do SSOR por substituições para frente e para trás
- 3.5 Critério de parada, tolerância (1e-8) e limite de iterações (10000)

## 4. Experimentos computacionais

- 4.1 Ambiente: CPU, RAM, SO, versões do Python, NumPy e numba
- 4.2 Configurações: n ∈ {100, 1000, 10000, 100000}; w ∈ {1.0, …, 2.0} e sem pré-condicionador
- 4.3 Tabela: iterações × (n, w)
- 4.4 Tabela: tempo total e tempo por iteração × (n, w)
- 4.5 Gráficos: ‖b − A xₖ‖₂ e ‖xₖ − xₑ‖₂ por iteração (eixo y em escala log), um par por n

## 5. Análise dos resultados

### 5.1 Efeito do pré-condicionamento e de w
TODO

### 5.2 Custo computacional
- Custo por iteração: 1 produto A·p (O(nnz)) + 1 aplicação do SSOR (≈ 2·nnz) + O(n) em operações vetoriais → O(n)
- Custo total: O(k(n) · n). Como k varia com n?
- Comparação entre o observado (gráfico log-log de tempo contra n) e o teórico
TODO

### 5.3 Memória: esparsa × densa
| n | nnz | Esparsa (bytes) | Densa 8n² (bytes) | Razão |
|---|-----|-----------------|-------------------|-------|
| 100 | | | 80 000 | |
| 1 000 | | | 8 000 000 | |
| 10 000 | | | 800 000 000 | |
| 100 000 | | | 80 000 000 000 | |

TODO: a partir de que n a densa fica impraticável na máquina usada.

## 6. Conclusão

TODO: melhor w encontrado, ganhos, limitações e possíveis melhorias.

## Referências

TODO
