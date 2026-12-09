"""Gradientes Conjugados pré-condicionado.

Algoritmo (M = I dá o CG sem pré-condicionador):

    r₀ = b − A x₀;  z₀ = M⁻¹ r₀;  p₀ = z₀
    para k = 0, 1, …:
        αₖ   = (rₖᵀ zₖ) / (pₖᵀ A pₖ)
        xₖ₊₁ = xₖ + αₖ pₖ
        rₖ₊₁ = rₖ − αₖ A pₖ
        parar se ‖rₖ₊₁‖₂ / ‖b‖₂ < tol
        zₖ₊₁ = M⁻¹ rₖ₊₁
        βₖ   = (rₖ₊₁ᵀ zₖ₊₁) / (rₖᵀ zₖ)
        pₖ₊₁ = zₖ₊₁ + βₖ pₖ

Critério de parada e registro do histórico: ver docs/decisoes-tecnicas.md, seções 5 e 6.
"""

from dataclasses import dataclass, field
from typing import Callable, Optional

import numpy as np

from .matriz_esparsa import MatrizCSR

TOLERANCIA = 1e-8
MAX_ITERACOES = 10_000

# Recebe r e devolve z = M⁻¹ r. None = sem pré-condicionador.
Precondicionador = Optional[Callable[[np.ndarray], np.ndarray]]


@dataclass
class ResultadoCG:
    x: np.ndarray
    iteracoes: int
    convergiu: bool
    residuo_relativo: float  # ‖rₖ‖₂ / ‖b‖₂ no fim (resíduo da recorrência)
    # Preenchidos só quando registrar_historico=True. Índice k = iteração (inclui k = 0).
    norma_residuo: list = field(default_factory=list)  # ‖b − A xₖ‖₂ (resíduo verdadeiro)
    norma_erro: list = field(default_factory=list)     # ‖xₖ − xₑ‖₂


def gradientes_conjugados(
    A: MatrizCSR,
    b: np.ndarray,
    precondicionador: Precondicionador = None,
    tol: float = TOLERANCIA,
    max_iter: int = MAX_ITERACOES,
    registrar_historico: bool = False,
    x_exato: Optional[np.ndarray] = None,
) -> ResultadoCG:
    """Resolve Ax = b a partir de x₀ = 0.

    Com registrar_historico=True, guarda as normas do resíduo verdadeiro e do erro
    em toda iteração (exige x_exato). Esse modo não deve ser cronometrado.
    """
    if registrar_historico and x_exato is None:
        raise ValueError("registrar_historico exige x_exato")

    aplicar_M = precondicionador if precondicionador is not None else (lambda r: r.copy())

    x = np.zeros(A.n)
    r = b.copy()  # r₀ = b − A·0
    z = aplicar_M(r)
    p = z.copy()
    rz = r @ z
    norma_b = np.linalg.norm(b)

    hist_res, hist_err = [], []

    def registrar():
        hist_res.append(float(np.linalg.norm(b - A.multiplicar(x))))
        hist_err.append(float(np.linalg.norm(x - x_exato)))

    if registrar_historico:
        registrar()

    residuo_rel = np.linalg.norm(r) / norma_b if norma_b > 0 else 0.0
    convergiu = residuo_rel < tol
    k = 0
    while not convergiu and k < max_iter:
        Ap = A.multiplicar(p)
        alpha = rz / (p @ Ap)
        x += alpha * p
        r -= alpha * Ap
        k += 1

        if registrar_historico:
            registrar()

        residuo_rel = np.linalg.norm(r) / norma_b
        if residuo_rel < tol:
            convergiu = True
            break

        z = aplicar_M(r)
        rz_novo = r @ z
        beta = rz_novo / rz
        rz = rz_novo
        p = z + beta * p

    return ResultadoCG(
        x=x,
        iteracoes=k,
        convergiu=convergiu,
        residuo_relativo=float(residuo_rel),
        norma_residuo=hist_res,
        norma_erro=hist_err,
    )
