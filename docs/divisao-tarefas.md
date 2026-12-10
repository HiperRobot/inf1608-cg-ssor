# Divisão de tarefas

As etapas de implementação, experimentos e a primeira versão do relatório foram feitas pelo Thiago.
O Francisco e o Lucas ficam com a **revisão e correção**. Revisem pelo GitHub: abram uma *issue* para cada
problema encontrado, ou uma branch com pull request para cada correção.

## Status das etapas

| # | Etapa | Arquivo(s) | Feito por | Revisor | Status |
|---|-------|------------|-----------|---------|--------|
| 1 | Matriz em CSR (simetria, colisões) | `src/matriz_esparsa.py` | Thiago | Francisco | aguardando revisão |
| 2 | Produto A·x e `b = A·xₑ` | `src/matriz_esparsa.py` | Thiago | Francisco | aguardando revisão |
| 3 | CG (com e sem pré-condicionador) | `src/gradientes_conjugados.py` | Thiago | Francisco | aguardando revisão |
| 4 | SSOR (`aplicar_ssor`) | `src/precondicionador.py` | Thiago | Francisco | aguardando revisão |
| 5 | Grade de experimentos e CSVs | `src/experimentos.py` | Thiago | Lucas | aguardando revisão |
| 6 | Gráficos e tabelas | `src/graficos.py` | Thiago | Lucas | aguardando revisão |
| 7 | Análise de memória e espectral | `src/matriz_esparsa.py`, `src/analise_espectral.py` | Thiago | Lucas | aguardando revisão |
| 8 | Relatório no template do curso (4–6 págs.) | `tools/gerar_relatorio.py` → `docs/relatorio_INF1608.pdf` | Thiago | Francisco e Lucas | aguardando revisão |
| 9 | Zip de entrega (PDF + código) | `python tools/gerar_entrega.py` | Thiago | — | pronto (regerar após as revisões) |
| 10 | Preencher as matrículas e entregar no EAD | `AUTORES` em `tools/gerar_relatorio.py` | a definir | — | a fazer |

## Checklist do Francisco (parte numérica e seções 2, 3 e 5.1 do relatório)

- [ ] Rodar `pytest` (29 testes devem passar)
- [ ] Conferir a construção da matriz contra o enunciado (colisões em i = 0, 1, 2) — `docs/decisoes-tecnicas.md` §1
- [ ] Conferir o algoritmo do CG pré-condicionado e o critério de parada
- [ ] Conferir as substituições para frente/para trás do SSOR (o teste compara com M denso)
- [ ] Revisar a argumentação de que A é SPD e a explicação do efeito de w (§2 e §5.1)

## Checklist do Lucas (experimentos e seções 4, 5.2 e 5.3 do relatório)

- [ ] Rodar `python -m src.experimentos` e `python -m src.graficos` e conferir se os números batem (tempos variam com a máquina)
- [ ] Revisar a legibilidade dos gráficos em `graficos/`
- [ ] Conferir a tabela de memória e as contas de bytes (§5.3)
- [ ] Conferir a análise de custo (§5.2): custo por iteração versus total, e teoria versus medido
- [ ] Revisar o texto do relatório inteiro (clareza, português, numeração das tabelas)

## Como revisar o relatório

O PDF entregue é `docs/relatorio_INF1608.pdf`. O texto fica nas constantes do início de `tools/gerar_relatorio.py`.
Para sugerir mudanças, abram uma *issue* ou comentem uma cópia do `.docx`; quem aplicar edita o texto no script e roda
`python tools/gerar_relatorio.py`, que regera o .docx e o PDF e avisa se passar de 6 páginas.

## Combinados

- `pytest` precisa passar antes do merge.
- Decisões que afetam os resultados vão para `docs/decisoes-tecnicas.md`.
- Os resultados finais (`resultados/` e `graficos/`) são gerados numa única máquina, a do Thiago, para que
  os tempos sejam comparáveis. Quem rodar em outra máquina não deve commitar `resultados/` por cima.
