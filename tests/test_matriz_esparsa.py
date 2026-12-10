import numpy as np
import pytest

from src.matriz_esparsa import (
    construir_matriz,
    lado_direito,
    memoria_densa_bytes,
    memoria_esparsa_bytes,
)


def matriz_densa_referencia(n):
    """Construção literal das regras do enunciado, em matriz densa (só para n pequeno)."""
    A = np.zeros((n, n))
    for i in range(n):
        for j in (i + 1, i + 2, 2 * i):
            if j < n and j != i:
                A[i, j] = A[j, i] = 0.5
    for i in range(n):
        A[i, i] = i + 1  # por último: nenhuma regra fora da diagonal sobrescreve a diagonal
    return A


@pytest.mark.parametrize("n", [1, 2, 3, 4, 5, 8, 17, 100])
def test_igual_a_referencia_densa(n):
    assert np.array_equal(construir_matriz(n).para_densa(), matriz_densa_referencia(n))


def test_diagonal_nao_sobrescrita_e_colisoes_unicas():
    A = construir_matriz(10).para_densa()
    assert A[0, 0] == 1.0  # i = 0 na regra 2i não toca a diagonal
    assert A[1, 2] == 0.5 and A[2, 4] == 0.5  # colisões guardadas uma vez, sem somar


def test_simetrica_e_definida_positiva():
    A = construir_matriz(200).para_densa()
    assert np.array_equal(A, A.T)
    assert np.linalg.eigvalsh(A).min() > 0


@pytest.mark.parametrize("n", [100, 1000])
def test_colunas_ordenadas_e_uma_diagonal_por_linha(n):
    A = construir_matriz(n)
    for i in range(n):
        cols = A.indices[A.indptr[i] : A.indptr[i + 1]]
        assert np.all(np.diff(cols) > 0)
        assert np.count_nonzero(cols == i) == 1


def test_multiplicacao_igual_a_densa():
    n = 300
    A = construir_matriz(n)
    x = np.random.default_rng(0).standard_normal(n)
    assert np.allclose(A.multiplicar(x), A.para_densa() @ x)


def test_lado_direito_e_soma_das_linhas():
    A = construir_matriz(50)
    assert np.allclose(lado_direito(A), A.para_densa().sum(axis=1))


@pytest.mark.parametrize("n", [100, 1000, 10_000, 100_000])
def test_nnz_linear_em_n(n):
    A = construir_matriz(n)
    # diagonal + no máximo 6 vizinhos por linha
    assert n <= A.nnz <= 7 * n


def test_memoria():
    A = construir_matriz(1000)
    mem = memoria_esparsa_bytes(A)
    assert mem["total"] == 12 * A.nnz + 4 * (A.n + 1)
    assert memoria_densa_bytes(100_000) == 80_000_000_000


def test_elemento_por_busca_binaria():
    n = 40
    A = construir_matriz(n)
    densa = matriz_densa_referencia(n)
    for i in range(n):
        for j in range(n):
            assert A.elemento(i, j) == densa[i, j]
