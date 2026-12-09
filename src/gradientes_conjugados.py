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

Etapa 3 da divisão de tarefas.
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
    raise NotImplementedError("Etapa 3: a implementar")
