"""Análise espectral (n pequeno, matrizes densas) para explicar o efeito de w.

Uso:  python -m src.analise_espectral   -> resultados/espectro.csv

Para cada n e w calcula os autovalores de M⁻¹A (problema generalizado A v = λ M v) e o
número de condição κ(M⁻¹A) = λ_max / λ_min, que governa a convergência do CG pré-condicionado.
Também calcula κ(A) (CG sem pré-condicionador) e o raio espectral da iteração de Jacobi.
Usa scipy.linalg.eigh, só para esta análise; o método em si não depende do SciPy.
"""

import csv

import numpy as np
from scipy.linalg import eigh

from .experimentos import PASTA, VALORES_W
from .matriz_esparsa import construir_matriz

VALORES_N_ESPECTRO = [100, 1000, 2000]


def ssor_denso(A, w):
    D = np.diag(np.diag(A))
    L, U = np.tril(A, -1), np.triu(A, 1)
    return (D + w * L) @ np.diag(1 / np.diag(A)) @ (D + w * U)


def main():
    linhas = []
    for n in VALORES_N_ESPECTRO:
        A = construir_matriz(n).para_densa()
        ev = np.linalg.eigvalsh(A)
        d = np.diag(A)
        jacobi = np.abs(np.linalg.eigvalsh((A - np.diag(d)) / np.sqrt(np.outer(d, d)))).max()
        linhas.append({"n": n, "w": "", "lambda_min": ev[0], "lambda_max": ev[-1],
                       "kappa": ev[-1] / ev[0], "raio_jacobi": jacobi})
        print(f"n={n:5d} sem pré-cond.  κ(A) = {ev[-1] / ev[0]:10.2f}   λmin(A) = {ev[0]:.4f}   ρ(Jacobi) = {jacobi:.4f}")
        for w in VALORES_W:
            mu = eigh(A, ssor_denso(A, w), eigvals_only=True)
            linhas.append({"n": n, "w": w, "lambda_min": mu[0], "lambda_max": mu[-1],
                           "kappa": mu[-1] / mu[0], "raio_jacobi": jacobi})
            print(f"n={n:5d} SSOR w={w:.1f}     κ(M⁻¹A) = {mu[-1] / mu[0]:8.4f}   λ ∈ [{mu[0]:.4f}, {mu[-1]:.4f}]")

    PASTA.mkdir(exist_ok=True)
    with open(PASTA / "espectro.csv", "w", newline="", encoding="utf-8") as f:
        esc = csv.DictWriter(f, fieldnames=list(linhas[0].keys()))
        esc.writeheader()
        esc.writerows(linhas)


if __name__ == "__main__":
    main()
