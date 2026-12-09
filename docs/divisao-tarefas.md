# Divisão de tarefas

Proposta inicial: cada um assume uma frente, e todos revisam o relatório. Atualizem a coluna de
status (`a fazer` / `em andamento` / `pronto` / `revisado`) e trabalhem em branches com pull request.

## Etapas (em ordem de dependência)

| # | Etapa | Arquivo(s) | Responsável | Status |
|---|-------|------------|-------------|--------|
| 1 | Construir a matriz em CSR e validar simetria e colisões | `src/matriz_esparsa.py` | Thiago | pronto |
| 2 | Multiplicação A·x e `b = A·xₑ` | `src/matriz_esparsa.py` | Thiago | pronto |
| 3 | CG sem pré-condicionador e validação com n = 100 | `src/gradientes_conjugados.py` | _a definir_ | a fazer |
| 4 | SSOR (`aplicar_ssor`) e teste com w = 1.0 | `src/precondicionador.py` | _a definir_ | a fazer |
| 5 | Grade de experimentos, cronometragem e CSVs | `src/experimentos.py` | _a definir_ | a fazer |
| 6 | Gráficos de resíduo/erro e tabelas | `src/graficos.py` | _a definir_ | a fazer |
| 7 | Análise de memória (tabela densa × esparsa) | `src/matriz_esparsa.py`, relatório | _a definir_ | a fazer |
| 8 | Relatório: redação, análise e conclusão | `docs/relatorio.md` | todos | a fazer |

Sugestão de divisão:

- **Thiago:** etapas 1, 2 e 5, além da integração.
- **Francisco:** etapas 3 e 4 (núcleo numérico: CG + SSOR).
- **Lucas:** etapas 6 e 7 (gráficos, tabelas e análise de memória).
- **Todos:** relatório. Cada um escreve a seção da sua parte.

## Combinados

- Toda função nova vem com um teste em `tests/`. `pytest` precisa passar antes do merge.
- Decisões que afetam os resultados vão para `docs/decisoes-tecnicas.md`.
- Os resultados finais (`resultados/` e `graficos/`) são gerados **numa única máquina**, para que os
  tempos sejam comparáveis. A configuração dessa máquina (CPU, RAM, SO e versões) entra no relatório.
