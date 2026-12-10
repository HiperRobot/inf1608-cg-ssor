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
| Thiago Henriques | [@HiperRobot](https://github.com/HiperRobot) |
| Francisco Fleury | _a definir_ |
| Lucas Erbisti    | _a definir_ |

A divisão de tarefas e o status estão em [docs/divisao-tarefas.md](docs/divisao-tarefas.md).

## Entregáveis

1. **Código-fonte** (`src/`): matriz esparsa, CG pré-condicionado, SSOR, experimentos e gráficos.
2. **Dados experimentais** (`resultados/`): tabela-resumo e histórico por iteração de cada configuração.
3. **Gráficos** (`graficos/`): norma do resíduo e norma do erro por iteração, comparando valores de `w`.
4. **Relatório** no template do curso (4–6 páginas): [docs/relatorio_INF1608.pdf](docs/relatorio_INF1608.pdf)
   (gerado por `tools/gerar_relatorio.py` a partir de [docs/template/](docs/template/)). Uma versão estendida,
   sem limite de páginas e **não entregue**, está em [docs/relatorio_estendido.md](docs/relatorio_estendido.md).

**Entrega no EAD:** um único `.zip` com o relatório em PDF e o código, gerado por `python tools/gerar_entrega.py`
(→ `entrega/INF1608_Projeto_CG_SSOR.zip`).

## Principais resultados

| n = 100 000 | iterações | tempo |
|---|---:|---:|
| CG sem pré-condicionador | 1139 | 3,65 s |
| CG + SSOR, w = 1.0 (melhor) | 2 | 15 ms |
| CG + SSOR, w = 2.0 | 6 | 45 ms |

- w = 1.0 é o melhor para todos os n; o sobre-relaxamento aumenta κ(M⁻¹A) de 1,23 para 2,86.
- Custo por iteração O(n); custo total O(n) com SSOR e O(n^1,5) sem pré-condicionador.
- Memória: 7,6 MB (CSR) contra 80 GB (densa) em n = 100 000.

## Como rodar

Requer Python 3.11+.

```bash
python -m venv .venv
# Windows: .venv\Scripts\activate    |    Linux/macOS: source .venv/bin/activate
pip install -r requirements.txt

pytest                          # testes de validação
python -m src.experimentos      # roda todas as configurações -> resultados/
python -m src.graficos          # gera os gráficos e tabelas a partir de resultados/ -> graficos/
python -m src.analise_espectral # espectro de M⁻¹A por w (explica o efeito de w) -> resultados/espectro.csv
python tools/gerar_relatorio.py # relatório no template -> docs/relatorio_INF1608.docx/.pdf (PDF via Word)
python tools/gerar_entrega.py   # zip de entrega (PDF + código) -> entrega/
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
│   ├── analise_espectral.py      # κ(M⁻¹A) e agrupamento de autovalores por w (n pequeno)
│   └── graficos.py               # gráficos de convergência e tabelas
├── tests/                        # validação de cada etapa (rodar com pytest)
├── resultados/                   # CSVs gerados pelos experimentos
├── graficos/                     # figuras geradas
├── tools/                        # geração do relatório no template e do zip de entrega
└── docs/
    ├── enunciado-oficial.pdf     # enunciado do professor (referência oficial)
    ├── enunciado.md              # resumo do que o professor pede
    ├── decisoes-tecnicas.md      # escolhas de implementação e armadilhas encontradas
    ├── divisao-tarefas.md        # quem faz o quê
    ├── template/                 # template do relatório fornecido pelo professor
    ├── relatorio_INF1608.docx/.pdf  # relatório entregue (gerado)
    └── relatorio_estendido.md    # versão longa, de apoio (não entregue)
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
