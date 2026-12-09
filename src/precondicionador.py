"""Pré-condicionador SSOR: M = (D + wL) D⁻¹ (D + wU).

Nunca formamos M nem M⁻¹. Para obter z = M⁻¹ r:

    1. (D + wL) y = r     substituição para frente (i = 0 … n-1)
    2. u = D y
    3. (D + wU) z = u     substituição para trás  (i = n-1 … 0)

Na matriz CSR, com as colunas ordenadas dentro de cada linha, a linha i se divide em
L (colunas < i), D (coluna == i) e U (colunas > i). Cada passo custa O(nnz).
Ver docs/decisoes-tecnicas.md, seção 4.

Etapa 4 da divisão de tarefas.
"""

import numpy as np

from .matriz_esparsa import MatrizCSR


def posicoes_diagonal(A: MatrizCSR) -> np.ndarray:
    """Para cada linha i, a posição k em A.data/A.indices onde está A(i,i).

    Calcular uma vez e reutilizar em todas as aplicações do SSOR.
    """
    raise NotImplementedError("Etapa 4: a implementar")


def aplicar_ssor(A: MatrizCSR, diag_pos: np.ndarray, w: float, r: np.ndarray) -> np.ndarray:
    """Retorna z = M⁻¹ r para o SSOR com parâmetro w.

    Dica: escrever as duas substituições como funções com @jit (ver src/_jit.py),
    no mesmo estilo de matriz_esparsa._multiplicar.
    """
    raise NotImplementedError("Etapa 4: a implementar")
