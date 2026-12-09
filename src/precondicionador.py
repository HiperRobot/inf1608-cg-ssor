"""Pré-condicionador SSOR: M = (D + wL) D⁻¹ (D + wU).

Nunca formamos M nem M⁻¹. Para obter z = M⁻¹ r:

    1. (D + wL) y = r     substituição para frente (i = 0 … n-1)
    2. u = D y
    3. (D + wU) z = u     substituição para trás  (i = n-1 … 0)

Na matriz CSR, com as colunas ordenadas dentro de cada linha, a linha i se divide em
L (colunas < i), D (coluna == i) e U (colunas > i). Cada passo custa O(nnz).
Ver docs/decisoes-tecnicas.md, seção 4.
"""

import numpy as np

from ._jit import jit
from .matriz_esparsa import MatrizCSR


def posicoes_diagonal(A: MatrizCSR) -> np.ndarray:
    """Para cada linha i, a posição k em A.data/A.indices onde está A(i,i).

    Calcular uma vez e reutilizar em todas as aplicações do SSOR.
    """
    linhas = np.repeat(np.arange(A.n), np.diff(A.indptr))
    pos = np.flatnonzero(A.indices == linhas)
    if pos.size != A.n:
        raise ValueError("toda linha precisa de exatamente um elemento diagonal")
    return pos.astype(np.int32)


def aplicar_ssor(A: MatrizCSR, diag_pos: np.ndarray, w: float, r: np.ndarray) -> np.ndarray:
    """Retorna z = M⁻¹ r para o SSOR com parâmetro w."""
    y = np.empty(A.n)
    z = np.empty(A.n)
    _ssor(A.data, A.indices, A.indptr, diag_pos, float(w), r, y, z)
    return z


def criar_precondicionador_ssor(A: MatrizCSR, w: float):
    """Função r ↦ M⁻¹ r pronta para passar ao gradientes_conjugados."""
    diag_pos = posicoes_diagonal(A)
    y = np.empty(A.n)

    def aplicar(r):
        z = np.empty(A.n)
        _ssor(A.data, A.indices, A.indptr, diag_pos, float(w), r, y, z)
        return z

    return aplicar


@jit
def _ssor(data, indices, indptr, diag_pos, w, r, y, z):
    n = indptr.size - 1

    # 1. (D + wL) y = r  →  y_i = (r_i − w Σ_{j<i} a_ij y_j) / a_ii
    for i in range(n):
        d = diag_pos[i]
        s = r[i]
        for k in range(indptr[i], d):
            s -= w * data[k] * y[indices[k]]
        y[i] = s / data[d]

    # 2 e 3. (D + wU) z = D y  →  z_i = (a_ii y_i − w Σ_{j>i} a_ij z_j) / a_ii
    for i in range(n - 1, -1, -1):
        d = diag_pos[i]
        s = data[d] * y[i]
        for k in range(d + 1, indptr[i + 1]):
            s -= w * data[k] * z[indices[k]]
        z[i] = s / data[d]
