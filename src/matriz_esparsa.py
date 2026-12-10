"""Matriz esparsa do problema em formato CSR (Compressed Sparse Row).

A matriz é guardada em três arrays:

- ``data``    (float64, nnz): valores não nulos, linha a linha
- ``indices`` (int32,   nnz): coluna de cada valor, em ordem crescente dentro da linha
- ``indptr``  (int32,   n+1): a linha i ocupa ``data[indptr[i]:indptr[i+1]]``

Equivale ao "vetor de vetores" sugerido no enunciado, com as linhas concatenadas.
Ver docs/decisoes-tecnicas.md, seções 1 e 3.
"""

from dataclasses import dataclass

import numpy as np

from ._jit import jit

VALOR_FORA_DIAGONAL = 0.5


@dataclass(frozen=True)
class MatrizCSR:
    n: int
    data: np.ndarray
    indices: np.ndarray
    indptr: np.ndarray

    @property
    def nnz(self) -> int:
        return int(self.data.size)

    def elemento(self, i: int, j: int) -> float:
        """A(i,j) por busca binária na linha i (as colunas estão ordenadas). O(log nnz_linha)."""
        ini, fim = self.indptr[i], self.indptr[i + 1]
        k = ini + np.searchsorted(self.indices[ini:fim], j)
        return float(self.data[k]) if k < fim and self.indices[k] == j else 0.0

    def multiplicar(self, x: np.ndarray) -> np.ndarray:
        """Retorna A·x percorrendo apenas os não nulos (O(nnz))."""
        y = np.empty(self.n, dtype=np.float64)
        _multiplicar(self.data, self.indices, self.indptr, x, y)
        return y

    def para_densa(self) -> np.ndarray:
        """Converte para matriz densa. Use só em testes com n pequeno."""
        A = np.zeros((self.n, self.n))
        for i in range(self.n):
            ini, fim = self.indptr[i], self.indptr[i + 1]
            A[i, self.indices[ini:fim]] = self.data[ini:fim]
        return A


def construir_matriz(n: int) -> MatrizCSR:
    """Constrói a matriz A (n×n) do enunciado, com índices a partir de 0.

    A(i,i) = i+1;  A(i,i+1) = A(i,i+2) = A(i,2i) = 0.5, e os simétricos.

    As regras são atribuições: posições repetidas (i=1 → (1,2); i=2 → (2,4))
    são guardadas uma única vez, e a regra 2i é ignorada quando 2i == i (i=0).
    """
    if n < 1:
        raise ValueError("n deve ser >= 1")

    i = np.arange(n, dtype=np.int64)

    # Pares (linha, coluna) acima da diagonal, um array por regra.
    pares_sup = []
    for deslocamento in (1, 2):
        lin = i[: max(n - deslocamento, 0)]
        pares_sup.append((lin, lin + deslocamento))
    lin = i[(i >= 1) & (2 * i < n)]  # i = 0 cairia na diagonal
    pares_sup.append((lin, 2 * lin))

    lin_sup = np.concatenate([p[0] for p in pares_sup])
    col_sup = np.concatenate([p[1] for p in pares_sup])

    # Remove duplicatas (ex.: (1,2) e (2,4) aparecem em duas regras).
    chaves = np.unique(lin_sup * n + col_sup)
    lin_sup, col_sup = chaves // n, chaves % n

    # Monta a matriz completa: diagonal + superior + inferior (simétrica).
    linhas = np.concatenate([i, lin_sup, col_sup])
    colunas = np.concatenate([i, col_sup, lin_sup])
    valores = np.concatenate(
        [i + 1.0, np.full(2 * lin_sup.size, VALOR_FORA_DIAGONAL)]
    )

    ordem = np.lexsort((colunas, linhas))  # ordena por linha e, dentro dela, por coluna
    linhas, colunas, valores = linhas[ordem], colunas[ordem], valores[ordem]

    indptr = np.zeros(n + 1, dtype=np.int32)
    np.cumsum(np.bincount(linhas, minlength=n), out=indptr[1:])

    return MatrizCSR(
        n=n,
        data=valores.astype(np.float64),
        indices=colunas.astype(np.int32),
        indptr=indptr,
    )


def solucao_exata(n: int) -> np.ndarray:
    return np.ones(n, dtype=np.float64)


def lado_direito(A: MatrizCSR) -> np.ndarray:
    """b = A·xₑ, com xₑ = (1, …, 1)."""
    return A.multiplicar(solucao_exata(A.n))


def memoria_esparsa_bytes(A: MatrizCSR) -> dict:
    """Memória ocupada pelos arrays da matriz CSR, separada por componente."""
    return {
        "valores": A.data.nbytes,
        "indices": A.indices.nbytes,
        "ponteiros_linha": A.indptr.nbytes,
        "total": A.data.nbytes + A.indices.nbytes + A.indptr.nbytes,
        "bytes_valor": A.data.itemsize,
        "bytes_indice": A.indices.itemsize,
    }


def memoria_densa_bytes(n: int, bytes_por_valor: int = 8) -> int:
    """Estimativa da matriz densa equivalente (float64). Não aloca nada."""
    return bytes_por_valor * n * n


@jit
def _multiplicar(data, indices, indptr, x, y):
    n = indptr.size - 1
    for i in range(n):
        soma = 0.0
        for k in range(indptr[i], indptr[i + 1]):
            soma += data[k] * x[indices[k]]
        y[i] = soma
