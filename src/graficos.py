"""Gera gráficos e tabelas a partir de resultados/*.csv.

Uso:  python -m src.graficos

Gráficos planejados (salvos em graficos/):

- residuo_n{n}.png : ‖b − A xₖ‖₂ × k, uma curva por w e uma para o CG sem pré-condicionador (y em log)
- erro_n{n}.png    : ‖xₖ − xₑ‖₂ × k, idem
- iteracoes_vs_w.png : iterações × w, uma curva por n
- tempo_vs_n.png     : tempo total e tempo por iteração × n (log-log), com retas de referência O(n) e O(n²)

Etapa 6 da divisão de tarefas.
"""


def main():
    raise NotImplementedError("Etapa 6: a implementar")


if __name__ == "__main__":
    main()
