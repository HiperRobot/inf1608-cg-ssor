"""Gera gráficos (graficos/*.png) e tabelas (resultados/tabelas.md) a partir de resultados/*.csv.

Uso:  python -m src.graficos   (depois de python -m src.experimentos)

Figuras:
- residuo_por_w.png          ‖b − A xₖ‖₂ × k, uma curva por w, um painel por n
- erro_por_w.png             ‖xₖ − xₑ‖₂ × k, idem
- comparacao_sem_precond.png resíduo: CG sem pré-condicionador × SSOR (w = 1.0 e w = 2.0)
- iteracoes_vs_w.png         iterações até convergir × w, uma curva por n
- custo_vs_n.png             custo por operação e tempo total × n (log-log), com referência O(n)
- memoria_vs_n.png           bytes esparsa × densa × n, com a RAM da máquina

Cores: w é ordenado, então usa uma rampa sequencial de um só tom (azul claro → escuro).
O CG sem pré-condicionador é a referência neutra (cinza, tracejado).
"""

import csv
import json
from collections import defaultdict
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402
from matplotlib.colors import LinearSegmentedColormap  # noqa: E402

RAIZ = Path(__file__).resolve().parent.parent
RESULTADOS = RAIZ / "resultados"
GRAFICOS = RAIZ / "graficos"

TEXTO = "#191919"
TEXTO_SEC = "#666666"
GRADE = "#e6e6e6"
REFERENCIA = "#8a8a8a"   # CG sem pré-condicionador / retas de referência
AZUL = "#257de0"         # categórico 1
LARANJA = "#f47230"      # categórico 2
RAMPA = LinearSegmentedColormap.from_list("azul", ["#84b9f3", "#338ced", "#1b64be", "#0e3d7e"])

plt.rcParams.update({
    "figure.dpi": 150,
    "savefig.dpi": 200,
    "savefig.bbox": "tight",
    "font.size": 9,
    "axes.edgecolor": TEXTO_SEC,
    "axes.labelcolor": TEXTO,
    "axes.titlesize": 10,
    "axes.titleweight": "bold",
    "axes.spines.top": False,
    "axes.spines.right": False,
    "axes.grid": True,
    "grid.color": GRADE,
    "grid.linewidth": 0.6,
    "xtick.color": TEXTO_SEC,
    "ytick.color": TEXTO_SEC,
    "legend.frameon": False,
    "lines.linewidth": 1.6,
})


def ler_csv(nome):
    with open(RESULTADOS / nome, encoding="utf-8") as f:
        return list(csv.DictReader(f))


def chave(linha):
    """(n, w) com w = None para o CG sem pré-condicionador."""
    return int(linha["n"]), (float(linha["w"]) if linha["w"] else None)


def cor_w(w, ws):
    return RAMPA((w - min(ws)) / (max(ws) - min(ws)))


def carregar():
    resumo = ler_csv("resumo.csv")
    hist = defaultdict(lambda: {"k": [], "res": [], "err": []})
    for h in ler_csv("historico.csv"):
        d = hist[chave(h)]
        d["k"].append(int(h["k"]))
        d["res"].append(float(h["norma_residuo"]))
        d["err"].append(float(h["norma_erro"]))
    return resumo, hist


def norma_b(hist, n):
    return hist[(n, None)]["res"][0]  # x₀ = 0 ⇒ ‖b − A x₀‖ = ‖b‖


def fig_convergencia_por_w(resumo, hist, campo, ylabel, nome, tol):
    ns = sorted({int(r["n"]) for r in resumo})
    ws = sorted({float(r["w"]) for r in resumo if r["w"]})
    fig, eixos = plt.subplots(2, 2, figsize=(9, 6.6), sharey=False)
    for ax, n in zip(eixos.flat, ns):
        for w in ws:
            d = hist[(n, w)]
            ax.semilogy(d["k"], d[campo], marker="o", markersize=3.2, color=cor_w(w, ws),
                        label=f"w = {w:.1f}")
        if campo == "res":
            ax.axhline(tol * norma_b(hist, n), color=REFERENCIA, linestyle=":", linewidth=1)
            ax.annotate("tolerância · ‖b‖", xy=(0, tol * norma_b(hist, n)), xycoords=("axes fraction", "data"),
                        xytext=(4, -10), textcoords="offset points", ha="left", color=TEXTO_SEC, fontsize=7.5)
        ax.set_title(f"n = {n:,}".replace(",", "."))
        ax.set_xlabel("iteração k")
        ax.set_ylabel(ylabel)
        ax.xaxis.get_major_locator().set_params(integer=True)
    handles, labels = eixos.flat[0].get_legend_handles_labels()
    fig.legend(handles, labels, loc="center right", bbox_to_anchor=(1.07, 0.5), title="SSOR", fontsize=8)
    fig.tight_layout()
    fig.savefig(GRAFICOS / nome)
    plt.close(fig)


def fig_comparacao(resumo, hist, tol):
    ns = sorted({int(r["n"]) for r in resumo})
    fig, eixos = plt.subplots(2, 2, figsize=(9, 6.6))
    series = [(None, "CG sem pré-condicionador", REFERENCIA, "--"),
              (1.0, "SSOR w = 1.0", AZUL, "-"),
              (2.0, "SSOR w = 2.0", LARANJA, "-")]
    for ax, n in zip(eixos.flat, ns):
        for w, rotulo, cor, estilo in series:
            d = hist[(n, w)]
            ax.loglog(np.array(d["k"]) + 1, d["res"], color=cor, linestyle=estilo, label=rotulo,
                      marker=None if w is None else "o", markersize=3.2)
        ax.axhline(tol * norma_b(hist, n), color=REFERENCIA, linestyle=":", linewidth=1)
        it_cg = len(hist[(n, None)]["k"]) - 1
        ax.annotate(f"{it_cg} it", xy=(it_cg + 1, hist[(n, None)]["res"][-1]), xytext=(-4, 6),
                    textcoords="offset points", ha="right", color=TEXTO_SEC, fontsize=7.5)
        ax.set_title(f"n = {n:,}".replace(",", "."))
        ax.set_xlabel("k + 1 (escala log)")
        ax.set_ylabel("‖b − A xₖ‖₂")
    handles, labels = eixos.flat[0].get_legend_handles_labels()
    fig.legend(handles, labels, loc="upper center", ncol=3, bbox_to_anchor=(0.5, 1.03))
    fig.tight_layout()
    fig.savefig(GRAFICOS / "comparacao_sem_precond.png")
    plt.close(fig)


def fig_iteracoes_vs_w(resumo):
    ns = sorted({int(r["n"]) for r in resumo})
    cores = [RAMPA(t) for t in np.linspace(0, 1, len(ns))]
    fig, ax = plt.subplots(figsize=(6.4, 3.8))
    for n, cor in zip(ns, cores):
        linhas = sorted((float(r["w"]), int(r["iteracoes"])) for r in resumo if int(r["n"]) == n and r["w"])
        w, it = zip(*linhas)
        ax.plot(w, it, marker="o", markersize=4, color=cor, label=f"n = {n:,}".replace(",", "."))
    ax.set_xlabel("parâmetro de relaxação w")
    ax.set_ylabel("iterações até convergir")
    ax.set_ylim(bottom=0)
    ax.yaxis.get_major_locator().set_params(integer=True)
    ax.legend()
    fig.tight_layout()
    fig.savefig(GRAFICOS / "iteracoes_vs_w.png")
    plt.close(fig)


def fig_custo_vs_n(resumo):
    custo = ler_csv("custo_operacoes.csv")
    ns = np.array([int(c["n"]) for c in custo], dtype=float)
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(9.5, 3.8))

    for campo, rotulo, cor in [("tempo_ssor_s", "aplicar SSOR (M⁻¹r)", LARANJA),
                               ("tempo_matvec_s", "produto A·x", AZUL),
                               ("tempo_produto_escalar_s", "produto escalar", REFERENCIA)]:
        ax1.loglog(ns, [float(c[campo]) for c in custo], marker="o", markersize=4, color=cor, label=rotulo)
    ref = float(custo[-1]["tempo_matvec_s"]) * ns / ns[-1]
    ax1.loglog(ns, ref, color=TEXTO_SEC, linestyle=":", linewidth=1, label="referência O(n)")
    ax1.set_title("Custo de uma operação")
    ax1.set_xlabel("n")
    ax1.set_ylabel("tempo (s)")
    ax1.legend(fontsize=7.5)

    def tempos(w):
        linhas = sorted((int(r["n"]), float(r["tempo_s"])) for r in resumo
                        if (r["w"] == "" and w is None) or (r["w"] and w is not None and float(r["w"]) == w))
        return zip(*linhas)

    for w, rotulo, cor, estilo in [(None, "CG sem pré-condicionador", REFERENCIA, "--"),
                                   (1.0, "SSOR w = 1.0", AZUL, "-"),
                                   (2.0, "SSOR w = 2.0", LARANJA, "-")]:
        n_, t_ = tempos(w)
        ax2.loglog(n_, t_, marker="o", markersize=4, color=cor, linestyle=estilo, label=rotulo)
    t_ref = [float(r["tempo_s"]) for r in resumo if r["w"] and float(r["w"]) == 1.0 and int(r["n"]) == int(ns[-1])][0]
    ax2.loglog(ns, t_ref * ns / ns[-1], color=TEXTO_SEC, linestyle=":", linewidth=1, label="referência O(n)")
    ax2.set_title("Tempo total até convergir")
    ax2.set_xlabel("n")
    ax2.set_ylabel("tempo (s)")
    ax2.legend(fontsize=7.5)
    fig.tight_layout()
    fig.savefig(GRAFICOS / "custo_vs_n.png")
    plt.close(fig)


def fig_memoria(ram):
    mem = ler_csv("memoria.csv")
    ns = [int(m["n"]) for m in mem]
    fig, ax = plt.subplots(figsize=(6.4, 3.8))
    ax.loglog(ns, [int(m["bytes_densa"]) for m in mem], marker="o", markersize=4, color=LARANJA,
              label="densa (8n² bytes)")
    ax.loglog(ns, [int(m["bytes_esparsa_total"]) for m in mem], marker="o", markersize=4, color=AZUL,
              label="esparsa CSR (12·nnz + 4(n+1) bytes)")
    if ram:
        ax.axhline(ram, color=REFERENCIA, linestyle=":", linewidth=1)
        ax.annotate(f"RAM da máquina ({ram / 1e9:.1f} GB)", xy=(ns[0], ram), xytext=(2, 4),
                    textcoords="offset points", color=TEXTO_SEC, fontsize=7.5)
    ax.set_xlabel("n")
    ax.set_ylabel("memória (bytes)")
    ax.legend(loc="lower right")
    fig.tight_layout()
    fig.savefig(GRAFICOS / "memoria_vs_n.png")
    plt.close(fig)


def fmt_bytes(b):
    for unidade, fator in (("GB", 1e9), ("MB", 1e6), ("KB", 1e3)):
        if b >= fator:
            return f"{b / fator:.1f} {unidade}"
    return f"{b} B"


def tabelas(resumo, ram):
    ns = sorted({int(r["n"]) for r in resumo})
    por = {chave(r): r for r in resumo}
    ws = [None] + sorted({float(r["w"]) for r in resumo if r["w"]})
    cab = "| w | " + " | ".join(f"n = {n}" for n in ns) + " |\n|---|" + "---:|" * len(ns) + "\n"

    def nome(w):
        return "sem pré-cond." if w is None else f"{w:.1f}"

    out = ["# Tabelas geradas por src/graficos.py\n",
           "## Iterações até convergir\n", cab]
    out += [f"| {nome(w)} | " + " | ".join(
        por[(n, w)]["iteracoes"] + ("" if por[(n, w)]["convergiu"] == "True" else " (não conv.)")
        for n in ns) + " |\n" for w in ws]

    out += ["\n## Tempo total até convergir (ms, mediana)\n", cab]
    out += [f"| {nome(w)} | " + " | ".join(f"{float(por[(n, w)]['tempo_s']) * 1e3:.3f}" for n in ns) + " |\n"
            for w in ws]

    out += ["\n## Tempo por iteração (ms)\n", cab]
    out += [f"| {nome(w)} | " + " | ".join(f"{float(por[(n, w)]['tempo_por_iteracao_s']) * 1e3:.3f}"
                                            for n in ns) + " |\n" for w in ws]

    out += ["\n## Erro final ‖x̄ − xₑ‖₂\n", cab]
    out += [f"| {nome(w)} | " + " | ".join(f"{float(por[(n, w)]['norma_erro_final']):.2e}" for n in ns) + " |\n"
            for w in ws]

    custo = ler_csv("custo_operacoes.csv")
    out += ["\n## Custo das operações de uma iteração (µs, mediana)\n",
            "| n | nnz | A·x | SSOR (M⁻¹r) | produto escalar | construção da matriz |\n|---:|---:|---:|---:|---:|---:|\n"]
    out += [f"| {c['n']} | {c['nnz']} | {float(c['tempo_matvec_s']) * 1e6:.1f} | "
            f"{float(c['tempo_ssor_s']) * 1e6:.1f} | {float(c['tempo_produto_escalar_s']) * 1e6:.1f} | "
            f"{float(c['tempo_construcao_s']) * 1e6:.0f} |\n" for c in custo]

    mem = ler_csv("memoria.csv")
    out += ["\n## Memória: esparsa (CSR) × densa\n",
            "| n | nnz | valores (float64) | índices (int32) | ponteiros de linha (int32) | esparsa total | densa (float64) | densa / esparsa |\n"
            "|---:|---:|---:|---:|---:|---:|---:|---:|\n"]
    out += [f"| {m['n']} | {m['nnz']} | {fmt_bytes(int(m['bytes_valores']))} | {fmt_bytes(int(m['bytes_indices']))} | "
            f"{fmt_bytes(int(m['bytes_ponteiros_linha']))} | {fmt_bytes(int(m['bytes_esparsa_total']))} | "
            f"{fmt_bytes(int(m['bytes_densa']))} | {float(m['razao_densa_esparsa']):.0f}× |\n" for m in mem]
    if ram:
        out.append(f"\nRAM total da máquina: {fmt_bytes(ram)}. Maior n cuja matriz densa caberia "
                   f"inteira na RAM: n ≈ {int((ram / 8) ** 0.5):,}.\n".replace(",", "."))

    (RESULTADOS / "tabelas.md").write_text("".join(out), encoding="utf-8")


def main():
    GRAFICOS.mkdir(exist_ok=True)
    amb = json.loads((RESULTADOS / "ambiente.json").read_text(encoding="utf-8"))
    tol, ram = amb["tolerancia"], amb.get("ram_total_bytes")
    resumo, hist = carregar()

    fig_convergencia_por_w(resumo, hist, "res", "‖b − A xₖ‖₂", "residuo_por_w.png", tol)
    fig_convergencia_por_w(resumo, hist, "err", "‖xₖ − xₑ‖₂", "erro_por_w.png", tol)
    fig_comparacao(resumo, hist, tol)
    fig_iteracoes_vs_w(resumo)
    fig_custo_vs_n(resumo)
    fig_memoria(ram)
    tabelas(resumo, ram)
    print(f"Gráficos em {GRAFICOS} e tabelas em {RESULTADOS / 'tabelas.md'}")


if __name__ == "__main__":
    main()
