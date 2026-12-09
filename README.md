# INF1608 — Gradientes Conjugados com pré-condicionador SSOR em sistemas esparsos

Projeto final da disciplina **INF1608 – Análise Numérica** (Departamento de Informática, PUC-Rio).

Implementamos o método dos **Gradientes Conjugados (CG)** com pré-condicionador **SSOR**
`M = (D + wL) D⁻¹ (D + wU)` para resolver `Ax = b`, com `A` esparsa armazenada em formato
CSR, e avaliamos o efeito do parâmetro de relaxação `w ∈ [1.0, 2.0]` sobre iterações,
tempo e memória para `n ∈ {100, 1000, 10000, 100000}`.

📄 **Enunciado oficial:** [docs/enunciado-oficial.pdf](docs/enunciado-oficial.pdf) · resumo da equipe em [docs/enunciado.md](docs/enunciado.md)

## Equipe

| Integrante       | GitHub |
|------------------|--------|
| Thiago Pinto     | [@HiperRobot](https://github.com/HiperRobot) |
| Francisco Fleury | _a definir_ |
| Lucas Erbisti    | _a definir_ |

A divisão de tarefas e o status estão em [docs/divisao-tarefas.md](docs/divisao-tarefas.md).

## Entregáveis

1. **Código-fonte** (`src/`): matriz esparsa, CG pré-condicionado, SSOR, experimentos e gráficos.
2. **Dados experimentais** (`resultados/`): tabela-resumo e histórico por iteração de cada configuração.
3. **Gráficos** (`graficos/`): norma do resíduo e norma do erro por iteração, comparando valores de `w`.
4. **Relatório** (`docs/relatorio.md`, exportado para PDF no final): metodologia, resultados e as
   três análises pedidas (pré-condicionamento, custo computacional e memória).

## Como rodar

Requer Python 3.11+.

```bash
python -m venv .venv
# Windows: .venv\Scripts\activate    |    Linux/macOS: source .venv/bin/activate
pip install -r requirements.txt

pytest                          # testes de validação
python -m src.experimentos      # roda todas as configurações -> resultados/
python -m src.graficos          # gera os gráficos a partir de resultados/ -> graficos/
```

`numba` é opcional, mas recomendado: sem ele o código roda em Python puro e
`n = 100000` fica muito lento (as resoluções triangulares do SSOR não vetorizam).

## Estrutura

```
.
├── README.md
├── requirements.txt
├── pytest.ini
├── src/
│   ├── matriz_esparsa.py         # construção da matriz em CSR, A·x, nnz, estimativa de memória
│   ├── precondicionador.py       # aplicação de M⁻¹ (SSOR) via resoluções triangulares
│   ├── gradientes_conjugados.py  # CG pré-condicionado com registro do histórico
│   ├── experimentos.py           # grade n × w, cronometragem e escrita dos CSVs
│   └── graficos.py               # gráficos de convergência e tabelas
├── tests/                        # validação de cada etapa (rodar com pytest)
├── resultados/                   # CSVs gerados pelos experimentos
├── graficos/                     # figuras geradas
└── docs/
    ├── enunciado-oficial.pdf     # enunciado do professor (referência oficial)
    ├── enunciado.md              # resumo do que o professor pede
    ├── decisoes-tecnicas.md      # escolhas de implementação e armadilhas encontradas
    ├── divisao-tarefas.md        # quem faz o quê
    └── relatorio.md              # rascunho do relatório final
```

## Parâmetros fixos dos experimentos

| Parâmetro            | Valor |
|----------------------|-------|
| Estimativa inicial   | `x₀ = 0` |
| Solução exata        | `xₑ = (1, …, 1)`, com `b = A·xₑ` |
| Critério de parada   | `‖b − A xₖ‖₂ / ‖b‖₂ < 1e-8` |
| Limite de iterações  | `k_max = 10000` (igual para todas as configurações) |
| Valores de `n`       | 100, 1000, 10000, 100000 |
| Valores de `w`       | 1.0, 1.1, …, 2.0, mais o CG sem pré-condicionador como referência |

A justificativa de cada escolha está em [docs/decisoes-tecnicas.md](docs/decisoes-tecnicas.md).
