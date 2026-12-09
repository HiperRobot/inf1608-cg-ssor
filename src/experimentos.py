"""Roda a grade de experimentos e grava os CSVs em resultados/.

Uso:  python -m src.experimentos

Saídas planejadas:

- resultados/resumo.csv
    precondicionador, n, w, nnz, iteracoes, convergiu, tempo_s (mediana), tempo_por_iter_s,
    residuo_relativo_final, erro_final, memoria_esparsa_bytes, memoria_densa_bytes
- resultados/historico.csv  (formato longo, uma linha por iteração)
    precondicionador, n, w, k, norma_residuo, norma_erro
- resultados/ambiente.json
    CPU, RAM, SO, versões do Python, NumPy e numba, e se o numba estava ativo

Ver docs/decisoes-tecnicas.md, seção 6 (execução cronometrada + execução instrumentada).

Etapa 5 da divisão de tarefas.
"""

VALORES_N = [100, 1_000, 10_000, 100_000]
VALORES_W = [round(1.0 + 0.1 * j, 1) for j in range(11)]  # 1.0, 1.1, …, 2.0
REPETICOES_TEMPO = 3


def main():
    raise NotImplementedError("Etapa 5: a implementar")


if __name__ == "__main__":
    main()
