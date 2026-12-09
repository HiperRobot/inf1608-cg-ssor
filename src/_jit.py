"""Decorador `jit` opcional.

Com numba instalado, os laços sobre a matriz são compilados para código nativo.
Sem numba, as mesmas funções rodam em Python puro (corretas, porém lentas para n grande).
"""

try:
    from numba import njit as _njit

    NUMBA_DISPONIVEL = True

    def jit(func):
        return _njit(cache=True)(func)

except ImportError:  # pragma: no cover - depende do ambiente
    NUMBA_DISPONIVEL = False

    def jit(func):
        return func
