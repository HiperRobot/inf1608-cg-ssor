"""Roda a grade de experimentos e grava os CSVs em resultados/.

Uso:  python -m src.experimentos

Saídas:

- resultados/resumo.csv      uma linha por configuração (precondicionador, n, w)
- resultados/historico.csv   formato longo: uma linha por iteração k de cada configuração
- resultados/custo_operacoes.csv  tempo de uma A·x e de uma aplicação do SSOR, por n
- resultados/memoria.csv     memória esparsa (por componente) × densa, por n
- resultados/ambiente.json   máquina e versões usadas

Para cada configuração há duas execuções (docs/decisoes-tecnicas.md, seção 6):
uma cronometrada, sem histórico, e uma instrumentada, que registra as normas a cada iteração.
"""

import csv
import json
import os
import platform
import statistics
import sys
import time
from pathlib import Path

import numpy as np

from ._jit import NUMBA_DISPONIVEL
from .gradientes_conjugados import MAX_ITERACOES, TOLERANCIA, gradientes_conjugados
from .matriz_esparsa import (
    construir_matriz,
    lado_direito,
    memoria_densa_bytes,
    memoria_esparsa_bytes,
    solucao_exata,
)
from .precondicionador import criar_precondicionador_ssor

VALORES_N = [100, 1_000, 10_000, 100_000]
VALORES_W = [round(1.0 + 0.1 * j, 1) for j in range(11)]  # 1.0, 1.1, …, 2.0
SEM_PRECOND = "nenhum"
SSOR = "ssor"

# Cronometragem: repete até somar TEMPO_MINIMO_S (mínimo de REPETICOES_MIN execuções).
# Reportamos a mediana (valor principal) e o mínimo (menos sensível a interferências do SO).
REPETICOES_MIN = 7
TEMPO_MINIMO_S = 1.0

PASTA = Path(__file__).resolve().parent.parent / "resultados"


def cronometrar(func):
    """(mediana, mínimo, repetições) do tempo de func()."""
    tempos = []
    while len(tempos) < REPETICOES_MIN or sum(tempos) < TEMPO_MINIMO_S:
        t0 = time.perf_counter()
        func()
        tempos.append(time.perf_counter() - t0)
    return statistics.median(tempos), min(tempos), len(tempos)


def configuracoes():
    yield SEM_PRECOND, None
    for w in VALORES_W:
        yield SSOR, w


def aquecer_jit():
    """Compila as funções numba antes de cronometrar qualquer coisa."""
    A = construir_matriz(10)
    gradientes_conjugados(A, lado_direito(A), criar_precondicionador_ssor(A, 1.0))


def ram_total_bytes():
    try:
        if sys.platform == "win32":
            import ctypes

            class MEMORYSTATUSEX(ctypes.Structure):
                _fields_ = [("dwLength", ctypes.c_ulong), ("dwMemoryLoad", ctypes.c_ulong)] + [
                    (nome, ctypes.c_ulonglong)
                    for nome in ("total", "avail", "totpf", "availpf", "totvirt", "availvirt", "ext")
                ]

            st = MEMORYSTATUSEX()
            st.dwLength = ctypes.sizeof(st)
            ctypes.windll.kernel32.GlobalMemoryStatusEx(ctypes.byref(st))
            return int(st.total)
        return os.sysconf("SC_PAGE_SIZE") * os.sysconf("SC_PHYS_PAGES")
    except Exception:
        return None


def ambiente():
    import matplotlib
    import numba

    return {
        "so": platform.platform(),
        "processador": platform.processor(),
        "nucleos_logicos": os.cpu_count(),
        "ram_total_bytes": ram_total_bytes(),
        "python": platform.python_version(),
        "numpy": np.__version__,
        "numba": numba.__version__ if NUMBA_DISPONIVEL else None,
        "numba_ativo": NUMBA_DISPONIVEL,
        "matplotlib": matplotlib.__version__,
        "tolerancia": TOLERANCIA,
        "max_iteracoes": MAX_ITERACOES,
        "criterio_parada": "||r_k||_2 / ||b||_2 < tolerancia (r_k da recorrência do CG)",
        "repeticoes_min": REPETICOES_MIN,
        "tempo_minimo_s": TEMPO_MINIMO_S,
    }


def escrever_csv(caminho, linhas):
    with open(caminho, "w", newline="", encoding="utf-8") as f:
        escritor = csv.DictWriter(f, fieldnames=list(linhas[0].keys()))
        escritor.writeheader()
        escritor.writerows(linhas)


def main():
    PASTA.mkdir(exist_ok=True)
    aquecer_jit()

    resumo, historico, custo, memoria = [], [], [], []

    for n in VALORES_N:
        t0 = time.perf_counter()
        A = construir_matriz(n)
        t_construcao = time.perf_counter() - t0
        b, xe = lado_direito(A), solucao_exata(n)
        mem = memoria_esparsa_bytes(A)
        mem_densa = memoria_densa_bytes(n)

        memoria.append({
            "n": n,
            "nnz": A.nnz,
            "bytes_valores": mem["valores"],
            "bytes_indices": mem["indices"],
            "bytes_ponteiros_linha": mem["ponteiros_linha"],
            "bytes_esparsa_total": mem["total"],
            "bytes_densa": mem_densa,
            "razao_densa_esparsa": mem_densa / mem["total"],
        })

        # Custo das operações básicas de uma iteração.
        v = np.random.default_rng(0).standard_normal(n)
        M1 = criar_precondicionador_ssor(A, 1.0)
        t_matvec, _, _ = cronometrar(lambda: A.multiplicar(v))
        t_ssor, _, _ = cronometrar(lambda: M1(v))
        t_dot, _, _ = cronometrar(lambda: v @ v)
        custo.append({
            "n": n,
            "nnz": A.nnz,
            "tempo_construcao_s": t_construcao,
            "tempo_matvec_s": t_matvec,
            "tempo_ssor_s": t_ssor,
            "tempo_produto_escalar_s": t_dot,
        })

        for precond, w in configuracoes():
            M = None if w is None else criar_precondicionador_ssor(A, w)
            rotulo = "CG sem pré-condicionador" if w is None else f"SSOR w={w}"

            res = gradientes_conjugados(A, b, M)
            tempo, tempo_min, reps = cronometrar(lambda: gradientes_conjugados(A, b, M))

            inst = gradientes_conjugados(A, b, M, registrar_historico=True, x_exato=xe)
            assert inst.iteracoes == res.iteracoes, "instrumentação alterou o número de iterações"

            resumo.append({
                "precondicionador": precond,
                "n": n,
                "w": "" if w is None else w,
                "nnz": A.nnz,
                "iteracoes": res.iteracoes,
                "convergiu": res.convergiu,
                "tempo_s": tempo,
                "tempo_min_s": tempo_min,
                "repeticoes": reps,
                "tempo_por_iteracao_s": tempo / max(res.iteracoes, 1),
                "residuo_relativo_final": res.residuo_relativo,
                "norma_residuo_final": inst.norma_residuo[-1],
                "norma_erro_final": inst.norma_erro[-1],
            })
            for k, (nr, ne) in enumerate(zip(inst.norma_residuo, inst.norma_erro)):
                historico.append({
                    "precondicionador": precond,
                    "n": n,
                    "w": "" if w is None else w,
                    "k": k,
                    "norma_residuo": nr,
                    "norma_erro": ne,
                })
            print(f"n={n:>6}  {rotulo:<26} {res.iteracoes:>5} it  {tempo * 1e3:9.3f} ms"
                  f"  conv={res.convergiu}", flush=True)

    escrever_csv(PASTA / "resumo.csv", resumo)
    escrever_csv(PASTA / "historico.csv", historico)
    escrever_csv(PASTA / "custo_operacoes.csv", custo)
    escrever_csv(PASTA / "memoria.csv", memoria)
    (PASTA / "ambiente.json").write_text(json.dumps(ambiente(), indent=2, ensure_ascii=False),
                                         encoding="utf-8")
    print(f"\nResultados gravados em {PASTA}")


if __name__ == "__main__":
    main()
