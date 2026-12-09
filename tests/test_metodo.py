"""Testes do CG e do SSOR (etapas 3 e 4).

Ficam desativados até a implementação. Quem implementar remove o skip correspondente.
"""

import numpy as np
import pytest

from src.gradientes_conjugados import gradientes_conjugados
from src.matriz_esparsa import construir_matriz, lado_direito, solucao_exata
from src.precondicionador import aplicar_ssor, posicoes_diagonal

AGUARDANDO_CG = pytest.mark.skip(reason="etapa 3 (CG) ainda não implementada")
AGUARDANDO_SSOR = pytest.mark.skip(reason="etapa 4 (SSOR) ainda não implementada")


def ssor_denso(A, w):
    """M = (D + wL) D⁻¹ (D + wU), montada densa, só para conferência com n pequeno."""
    D = np.diag(np.diag(A))
    L, U = np.tril(A, -1), np.triu(A, 1)
    return (D + w * L) @ np.linalg.inv(D) @ (D + w * U)


@AGUARDANDO_SSOR
@pytest.mark.parametrize("w", [1.0, 1.5, 2.0])
def test_ssor_igual_a_resolver_M_denso(w):
    n = 60
    A = construir_matriz(n)
    r = np.random.default_rng(1).standard_normal(n)
    z = aplicar_ssor(A, posicoes_diagonal(A), w, r)
    assert np.allclose(z, np.linalg.solve(ssor_denso(A.para_densa(), w), r))


@AGUARDANDO_CG
def test_cg_sem_precondicionador_converge_para_um():
    A = construir_matriz(100)
    res = gradientes_conjugados(A, lado_direito(A))
    assert res.convergiu
    assert np.allclose(res.x, solucao_exata(100), atol=1e-6)


@AGUARDANDO_CG
def test_historico_comeca_em_k0_e_tem_uma_entrada_por_iteracao():
    n = 100
    A = construir_matriz(n)
    b, xe = lado_direito(A), solucao_exata(n)
    res = gradientes_conjugados(A, b, registrar_historico=True, x_exato=xe)
    assert len(res.norma_residuo) == len(res.norma_erro) == res.iteracoes + 1
    assert res.norma_residuo[0] == pytest.approx(np.linalg.norm(b))  # x₀ = 0
    assert res.norma_erro[0] == pytest.approx(np.sqrt(n))


@AGUARDANDO_SSOR
@AGUARDANDO_CG
@pytest.mark.parametrize("w", [1.0, 1.5, 2.0])
def test_cg_com_ssor_converge_e_usa_menos_iteracoes(w):
    n = 1000
    A = construir_matriz(n)
    b = lado_direito(A)
    diag = posicoes_diagonal(A)
    sem = gradientes_conjugados(A, b)
    com = gradientes_conjugados(A, b, precondicionador=lambda r: aplicar_ssor(A, diag, w, r))
    assert com.convergiu
    assert np.allclose(com.x, solucao_exata(n), atol=1e-6)
    assert com.iteracoes <= sem.iteracoes
