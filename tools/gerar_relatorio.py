"""Gera o relatório no template do curso: docs/relatorio_INF1608.docx e docs/relatorio_INF1608.pdf.

Uso:  python tools/gerar_relatorio.py        (depois de src.experimentos e src.graficos)

Abre o template do professor (docs/template/template_relatorio_INF1608.docx), mantém estilos, margens
e cabeçalho, apaga o texto de exemplo e escreve o relatório com os estilos do próprio template
(Title, Subtitle, Heading 2, Normal, Caption, Codigo, List Paragraph).
O PDF é exportado pelo Microsoft Word (ou pelo LibreOffice, se o Word não existir).

Marcação aceita nos textos: **negrito**, *itálico*, `código`, x_{subscrito}, x^{sobrescrito}.
O template pede de 4 a 6 páginas: o script avisa se passar disso.
"""

import copy
import os
import re
import shutil
import subprocess
import sys
from pathlib import Path

from docx import Document
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Cm, Pt

RAIZ = Path(__file__).resolve().parent.parent
TEMPLATE = RAIZ / "docs" / "template" / "template_relatorio_INF1608.docx"
SAIDA_DOCX = RAIZ / "docs" / "relatorio_INF1608.docx"
SAIDA_PDF = RAIZ / "docs" / "relatorio_INF1608.pdf"
GRAFICOS = RAIZ / "graficos"

# Preencher com as matrículas antes da entrega.
AUTORES = [
    ("Thiago Henriques", "2211171"),
    ("Francisco Fleury", "XXXXXXX"),
    ("Lucas Erbisti", "2310102"),
]

LARGURA_FIGURA = Cm(14.4)

# ---------------------------------------------------------------------------------------------
# Texto do relatório
# ---------------------------------------------------------------------------------------------

TITULO = "Gradientes Conjugados com Pré-condicionador SSOR em Sistemas Esparsos"

INTRODUCAO = [
    "O método dos Gradientes Conjugados (CG) resolve sistemas *Ax* = *b* com *A* simétrica definida "
    "positiva usando, a cada iteração, um produto matriz-vetor e operações entre vetores. Quando *A* é "
    "esparsa e apenas os elementos não nulos são armazenados e processados, cada iteração custa O(nnz) "
    "em vez de O(*n*^{2}).",
    "Este trabalho implementa o CG com o pré-condicionador SSOR, *M* = (*D* + *wL*)*D*^{−1}(*D* + *wU*), e "
    "avalia, para *n* = 100, 1.000, 10.000 e 100.000 e *w* ∈ [1,0; 2,0]: (i) o efeito do "
    "pré-condicionamento e do sobre-relaxamento no número de iterações e no tempo; (ii) o custo "
    "computacional em função de *n*; e (iii) a memória da representação esparsa em comparação com a "
    "densa. A implementação foi feita em Python (NumPy, com os laços compilados por numba) e está em "
    "github.com/HiperRobot/inf1608-cg-ssor.",
]

DESENVOLVIMENTO_1 = [
    "**Problema.** A matriz de teste tem *A*(*i*,*i*) = *i* + 1 e *A*(*i*,*i*+1) = *A*(*i*,*i*+2) = "
    "*A*(*i*,2*i*) = 0,5, além dos simétricos, com índices a partir de 0. As regras se sobrepõem em (1,2) e "
    "(2,4), e para *i* = 0 a regra 2*i* cairia na diagonal. Tratamos as regras como atribuições, o que "
    "dá nnz = 6*n* − 12. A solução exata é *x*_{e} = (1, …, 1), com *b* = *Ax*_{e} e *x*_{0} = 0. A matriz "
    "é simétrica, tem diagonal positiva e é irredutível e diagonal dominante (estritamente, exceto na "
    "linha 0, onde há igualdade), logo é definida positiva [1]. Numericamente, λ_{min}(*A*) ≈ 0,737 para "
    "todo *n* e λ_{max} ≈ *n*, de modo que κ(*A*) ≈ 1,36*n*.",
    "**Representação esparsa.** Seguimos a ideia do enunciado, em que cada linha guarda apenas pares "
    "(coluna, valor), mas com as linhas concatenadas no formato CSR [1]: um vetor `data` (float64, 8 B) "
    "e um vetor `indices` (int32, 4 B) com nnz posições cada, e um vetor `indptr` (int32, *n* + 1 "
    "posições) com o início de cada linha. As colunas ficam ordenadas. Assim, o acesso a *A*(*i*,*j*) é "
    "uma busca binária na linha *i*, e o produto *Ax* percorre cada linha acumulando "
    "`data[k]·x[indices[k]]`, em O(nnz). A ordenação também separa cada linha em *L* (*j* < *i*), "
    "*D* (*j* = *i*) e *U* (*j* > *i*).",
    "**Pré-condicionador SSOR.** Nunca formamos *M* nem *M*^{−1}. Como *M* = (*D* + *wL*)*D*^{−1}(*D* + *wU*), "
    "calcular *z* = *M*^{−1}*r* equivale a resolver dois sistemas triangulares esparsos, de cima para baixo e "
    "de baixo para cima:",
]

CODIGO_SSOR = [
    "para i = 0, ..., n-1:   y[i] = (r[i] - w * soma_{j<i} a[i,j]*y[j]) / a[i,i]",
    "para i = n-1, ..., 0:   z[i] = y[i] - (w / a[i,i]) * soma_{j>i} a[i,j]*z[j]",
]

DESENVOLVIMENTO_2 = [
    "Cada aplicação toca cada não nulo uma vez, logo custa O(nnz), o mesmo que um produto *Ax*. "
    "*M* = (*D* + *wL*)*D*^{−1}(*D* + *wL*)^{T} é simétrica definida positiva para qualquer *w*, inclusive "
    "*w* = 2. A forma clássica do SSOR traz o fator 1/(*w*(2 − *w*)), mas multiplicar *M* por uma "
    "constante não altera as iterações do CG [1].",
    "**Gradientes Conjugados.** O CG pré-condicionado [2] parte de *r*_{0} = *b*, *z*_{0} = *M*^{−1}*r*_{0} e "
    "*p*_{0} = *z*_{0}. A cada iteração calcula α_{k} = *r*_{k}^{T}*z*_{k} / *p*_{k}^{T}*Ap*_{k}, "
    "*x*_{k+1} = *x*_{k} + α_{k}*p*_{k}, *r*_{k+1} = *r*_{k} − α_{k}*Ap*_{k}, *z*_{k+1} = *M*^{−1}*r*_{k+1} e "
    "*p*_{k+1} = *z*_{k+1} + β_{k}*p*_{k}, com β_{k} = *r*_{k+1}^{T}*z*_{k+1} / *r*_{k}^{T}*z*_{k}. São um "
    "produto *Ap*, uma aplicação de *M*^{−1} e O(*n*) em operações vetoriais. Com *M* = *I* obtemos o CG "
    "sem pré-condicionador, usado como referência.",
    "**Protocolo.** Todas as configurações usam o mesmo critério de parada, o resíduo relativo "
    "‖*r*_{k}‖_{2}/‖*b*‖_{2} < 10^{−8}, e o mesmo limite de 10.000 iterações, que nunca foi atingido. Cada "
    "configuração roda duas vezes. A primeira é cronometrada: reportamos a mediana de pelo menos 7 "
    "execuções, depois de uma execução de aquecimento que exclui o tempo de compilação. A segunda é "
    "instrumentada e registra, desde *k* = 0, a norma do resíduo verdadeiro ‖*b* − *Ax*_{k}‖_{2} e a do "
    "erro ‖*x*_{k} − *x*_{e}‖_{2}. Máquina: notebook Intel Core i7-10610U (1,8 GHz, um núcleo usado), "
    "16,8 GB de RAM, Windows 11, Python 3.14, NumPy 2.5 e numba 0.68.",
]

RESULTADOS_1 = [
    "**Pré-condicionamento e sobre-relaxamento.** O SSOR é decisivo (Figuras 1 e 2). Sem ele, o CG precisa de "
    "54 a 1.139 iterações, número que cresce com *n* como √κ(*A*) ∝ √*n*: observamos fatores 2,9, 2,8 e "
    "2,6 a cada década, contra √10 ≈ 3,2 previsto [2]. Com SSOR bastam de 2 a 10 iterações, para "
    "qualquer *n*. Em *n* = 100.000, o tempo cai de 3,65 s para 15 ms, ou seja, 240 vezes menos.",
]

RESULTADOS_1B = [
    "A Figura 2 compara a convergência do resíduo. Sem pré-condicionador, ele decai lentamente ao longo "
    "de centenas de iterações. Com SSOR, cai várias ordens de grandeza já na primeira iteração.",
]

LEGENDA_COMPARACAO = ("Norma do resíduo ‖*b* − *Ax*_{k}‖_{2} para o CG sem pré-condicionador e com SSOR "
                      "(*w* = 1,0 e 2,0). Eixos logarítmicos; a linha pontilhada marca a tolerância.")

LEGENDA_TABELA = ("Número de iterações (it.) e tempo total até convergir (mediana, em ms) para o CG sem "
                  "pré-condicionador e com SSOR para cada *w*.")

RESULTADOS_2 = [
    "Ao contrário do que se poderia esperar, o sobre-relaxamento piora a convergência nesta matriz. Para "
    "todo *n*, o número de iterações cresce com *w*, e *w* = 1,0 (Gauss-Seidel simétrico) é o melhor. Em "
    "*n* = 100.000, *w* = 2,0 exige 3 vezes mais iterações e quase 3 vezes mais tempo. Como o custo de "
    "aplicar *M*^{−1} não depende de *w*, o tempo acompanha o número de iterações.",
    "Para explicar esse efeito, calculamos o espectro de *M*^{−1}*A* com matrizes densas (*n* = 100, 1.000 e "
    "2.000). O número de condição κ(*M*^{−1}*A*) não depende de *n* e cresce monotonamente com *w*: 1,23 "
    "(*w* = 1,0), 1,36 (1,2), 1,62 (1,4), 1,95 (1,6), 2,36 (1,8) e 2,86 (2,0). Além disso, com *w* = 1,0 "
    "apenas 7 autovalores ficam fora de [0,99; 1,01], contra 94 com *w* = 2,0 (*n* = 1.000). O CG converge "
    "em poucas iterações quando os autovalores estão agrupados [2]. A causa está na identidade "
    "*M* − *A* = (*w* − 1)(*L* + *U*) + *w*^{2}*LD*^{−1}*U*. Com *w* = 1 sobra apenas *LD*^{−1}*U*, cujos "
    "termos são da ordem de 0,25/*a*_{jj} e desaparecem nas linhas em que a diagonal *i* + 1 é grande. Com "
    "*w* > 1 surge o termo (*w* − 1)(*L* + *U*), de módulo 0,5(*w* − 1) em toda a matriz. Para uma matriz "
    "tão diagonal dominante, o Gauss-Seidel simétrico já é um pré-condicionador quase exato.",
]

LEGENDA_CONVERGENCIA = ("Norma do resíduo ‖*b* − *Ax*_{k}‖_{2} (acima) e do erro ‖*x*_{k} − *x*_{e}‖_{2} "
                        "(abaixo) a cada iteração, desde *k* = 0, para cada *w* (cor). A linha pontilhada "
                        "marca a tolerância 10^{−8}‖*b*‖_{2}.")

RESULTADOS_3 = [
    "A Figura 3 mostra a mesma ordem: as curvas mais claras (*w* próximo de 1) decaem mais rápido, tanto "
    "no resíduo quanto no erro. Com SSOR, o número de iterações chega a diminuir quando *n* cresce. "
    "Atribuímos isso ao fato de que as componentes difíceis estão ligadas às primeiras linhas, cujo peso "
    "em ‖*b*‖_{2} ∝ *n*^{1,5} fica pequeno. Uma consequência é que o critério relativo admite erros "
    "absolutos maiores para *n* grande. Como ‖*e*‖_{2} ≤ ‖*r*‖_{2}/λ_{min}(*A*) e ‖*b*‖_{2} ≈ 1,8·10^{7}, o "
    "erro pode chegar a 0,25 em *n* = 100.000; observamos 3·10^{−2} com *w* = 1,0. Nas 48 configurações, o resíduo verdadeiro final ficou abaixo "
    "de 10^{−8}‖*b*‖_{2} (no máximo 9,99·10^{−9}), igual ao resíduo calculado pela recorrência do método. "
    "Portanto, para esta matriz, não observamos a instabilidade numérica do CG mencionada no enunciado.",
    "**Custo computacional.** Cada iteração faz um produto *Ap* (≈ nnz = 6*n* operações), uma aplicação "
    "do SSOR (≈ nnz + 2*n*) e O(*n*) em produtos escalares e combinações de vetores. Portanto, o custo por "
    "iteração é O(nnz) = O(*n*). A Figura 4 (esquerda) confirma isso: de *n* = 10^{4} para 10^{5}, o "
    "produto *Ax* passa de 0,29 para 2,5 ms e o SSOR de 0,43 para 3,6 ms, cerca de 8,5 vezes contra 10 "
    "previsto. O SSOR custa cerca de 1,4 produto *Ax*. Para *n* pequeno as curvas se achatam, porque "
    "domina o custo fixo de cada chamada (≈ 10 µs).",
    "O custo total é o custo por iteração vezes o número de iterações. Sem pré-condicionador, *k* ∝ √*n* e "
    "o total é O(*n*^{1,5}): de *n* = 10^{4} para 10^{5}, o tempo cresceu 24,7 vezes (≈ 10^{1,39}). Com "
    "SSOR, *k* é limitado (2 a 5 iterações para *w* = 1) e o total é O(*n*): o tempo cresceu 6,5 vezes, "
    "porque o número de iterações caiu de 3 para 2. O comportamento observado está de acordo com o custo "
    "teórico. Para comparação, a Eliminação de Gauss densa custaria ≈ (2/3)*n*^{3} ≈ 7·10^{14} operações "
    "em *n* = 100.000 [3].",
]

LEGENDA_CUSTO = ("À esquerda, tempo de uma operação (mediana); à direita, tempo total até convergir. "
                 "Escalas logarítmicas. As retas de referência indicam crescimento O(*n*) e O(*n*^{1,5}).")

RESULTADOS_4 = [
    "**Memória.** A representação esparsa ocupa 12·nnz + 4(*n* + 1) bytes: 8 por valor, 4 por índice de "
    "coluna e 4 por ponteiro de linha. O cabeçalho de cada array NumPy acrescenta cerca de 100 bytes, o que "
    "é desprezível. A densa ocupa 8*n*^{2} bytes. Com nnz ≈ 6*n*, a razão entre as duas é ≈ *n*/9,5 "
    "(Figura 5). Uma lista Python de pares (coluna, valor), que seria a tradução literal do vetor de "
    "vetores, custaria cerca de 116 bytes por não nulo, o que justifica o uso do CSR.",
    "A máquina tem 16,8 GB de RAM. A matriz densa só caberia até *n* ≈ 45.800 e, descontando o sistema "
    "operacional e os vetores de trabalho, fica impraticável a partir de *n* ≈ 35.000 a 40.000. Em "
    "*n* = 100.000 ela exigiria 80 GB, contra 7,6 MB da esparsa. Os vetores de trabalho do CG somam "
    "5,6 MB nesse caso.",
]

LEGENDA_MEMORIA = ("Memória da matriz esparsa (CSR: valores float64 de 8 B; índices e ponteiros de linha "
                   "int32 de 4 B) e da densa equivalente (8*n*^{2} B, apenas estimada).")

CONCLUSAO = [
    "Implementamos o CG com pré-condicionador SSOR sobre uma matriz em formato CSR. O pré-condicionamento "
    "reduziu o número de iterações de até 1.139 para no máximo 10 e, em *n* = 100.000, o tempo de 3,65 s "
    "para 15 ms. A melhor configuração foi *w* = 1,0 (Gauss-Seidel simétrico), para todos os *n*: o "
    "sobre-relaxamento aumentou κ(*M*^{−1}*A*) de 1,23 para até 2,86 e dispersou os autovalores. O custo por "
    "iteração é O(*n*). O custo total é O(*n*) com SSOR e O(*n*^{1,5}) sem pré-condicionador, como as "
    "medições confirmaram. A representação esparsa ocupou 7,6 MB em *n* = 100.000, contra 80 GB da densa, "
    "que deixa de caber na memória da máquina por volta de *n* ≈ 40.000.",
]

REFERENCIAS = [
    "Y. Saad, *Iterative Methods for Sparse Linear Systems*, 2ª edição, SIAM, 2003.",
    "J. R. Shewchuk, “An Introduction to the Conjugate Gradient Method Without the Agonizing Pain”, "
    "relatório técnico CMU-CS-94-125, Carnegie Mellon University, 1994.",
    "G. H. Golub, C. F. Van Loan, *Matrix Computations*, 4ª edição, Johns Hopkins University Press, 2013.",
]

# ---------------------------------------------------------------------------------------------
# Montagem do documento
# ---------------------------------------------------------------------------------------------

TOKENS = re.compile(r"(\*\*.+?\*\*|\*[^*]+?\*|`[^`]+`|_\{[^}]*\}|\^\{[^}]*\})")


def escrever(paragrafo, texto, tamanho=None, negrito_base=False):
    """Adiciona runs ao parágrafo interpretando a marcação leve (aninhamento: *itálico* dentro de **negrito**)."""
    def run(t, bold=False, italic=False, code=False, sub=False, sup=False):
        r = paragrafo.add_run(t)
        r.bold = bold or negrito_base or None
        r.italic = italic or None
        if code:
            r.font.name = "Courier New"
            r.font.size = Pt(10)
        elif tamanho:
            r.font.size = tamanho
        if sub:
            r.font.subscript = True
        if sup:
            r.font.superscript = True

    def processar(t, bold=False):
        for parte in TOKENS.split(t):
            if not parte:
                continue
            if parte.startswith("**"):
                processar(parte[2:-2], bold=True)
            elif parte.startswith("*"):
                run(parte[1:-1], bold=bold, italic=True)
            elif parte.startswith("`"):
                run(parte[1:-1], code=True)
            elif parte.startswith("_{"):
                run(parte[2:-1], bold=bold, sub=True)
            elif parte.startswith("^{"):
                run(parte[2:-1], bold=bold, sup=True)
            else:
                run(parte, bold=bold)

    processar(texto)
    return paragrafo


class Relatorio:
    def __init__(self):
        self.doc = Document(TEMPLATE)
        modelo_ref = next(p for p in self.doc.paragraphs if p.style.name == "List Paragraph")
        self.ppr_referencia = copy.deepcopy(modelo_ref._p.pPr)
        corpo = self.doc.element.body
        for el in list(corpo):
            if el.tag != qn("w:sectPr"):
                corpo.remove(el)
        self.figuras = 0

    def par(self, texto, estilo="Normal"):
        return escrever(self.doc.add_paragraph(style=estilo), texto)

    def titulo(self, texto):
        self.doc.add_paragraph(texto, style="Title")

    def subtitulo(self, texto):
        self.doc.add_paragraph(texto, style="Subtitle")

    def secao(self, texto):
        p = self.doc.add_paragraph(texto, style="Heading 2")
        p.paragraph_format.keep_with_next = True

    def codigo(self, linhas):
        for i, linha in enumerate(linhas):
            p = self.doc.add_paragraph(linha, style="Codigo")
            p.paragraph_format.keep_with_next = i < len(linhas) - 1
            p.paragraph_format.space_after = Pt(4) if i == len(linhas) - 1 else Pt(0)

    def legenda(self, texto):
        self.figuras += 1
        return escrever(self.doc.add_paragraph(style="Caption"), f"Figura {self.figuras}: {texto}")

    def figura(self, caminho, legenda, largura=LARGURA_FIGURA):
        p = self.doc.add_paragraph(style="Caption")
        p.paragraph_format.keep_with_next = True
        p.paragraph_format.space_after = Pt(0)
        p.add_run().add_picture(str(caminho), width=largura)
        self.legenda(legenda)

    def tabela(self, linhas, legenda, larguras_cm, cabecalhos=1, mesclar=()):
        t = self.doc.add_table(rows=len(linhas), cols=len(linhas[0]))
        t.alignment = WD_TABLE_ALIGNMENT.CENTER
        self._bordas(t)
        for (r, c1, c2) in mesclar:
            t.cell(r, c1).merge(t.cell(r, c2))
        for i, linha in enumerate(linhas):
            for j, texto in enumerate(linha):
                if texto is None:
                    continue
                cel = t.cell(i, j)
                cel.width = Cm(larguras_cm[j])
                p = cel.paragraphs[0]
                p.style = self.doc.styles["Normal"]
                fmt = p.paragraph_format
                fmt.space_after = Pt(0)
                fmt.space_before = Pt(0)
                fmt.keep_with_next = True
                p.alignment = WD_ALIGN_PARAGRAPH.LEFT if j == 0 else WD_ALIGN_PARAGRAPH.CENTER
                escrever(p, texto, tamanho=Pt(9), negrito_base=i < cabecalhos)
                if i < cabecalhos:
                    self._sombrear(cel)
        for j, w in enumerate(larguras_cm):
            t.columns[j].width = Cm(w)
        self.legenda(legenda)

    def referencias(self, itens):
        for texto in itens:
            p = self.doc.add_paragraph(style="List Paragraph")
            p._p.insert(0, copy.deepcopy(self.ppr_referencia))
            escrever(p, texto)

    @staticmethod
    def _bordas(tabela):
        tblPr = tabela._tbl.tblPr
        bordas = OxmlElement("w:tblBorders")
        for lado, tam, cor in [("top", 8, "444444"), ("bottom", 8, "444444"), ("insideH", 2, "BBBBBB")]:
            b = OxmlElement(f"w:{lado}")
            b.set(qn("w:val"), "single")
            b.set(qn("w:sz"), str(tam))
            b.set(qn("w:space"), "0")
            b.set(qn("w:color"), cor)
            bordas.append(b)
        tblPr.append(bordas)
        margens = OxmlElement("w:tblCellMar")
        for lado in ("left", "right"):
            m = OxmlElement(f"w:{lado}")
            m.set(qn("w:w"), "60")
            m.set(qn("w:type"), "dxa")
            margens.append(m)
        tblPr.append(margens)

    @staticmethod
    def _sombrear(celula):
        sombra = OxmlElement("w:shd")
        sombra.set(qn("w:val"), "clear")
        sombra.set(qn("w:color"), "auto")
        sombra.set(qn("w:fill"), "EDEDED")
        celula._tc.get_or_add_tcPr().append(sombra)

    def salvar(self, caminho):
        self.doc.save(caminho)


def ler_tabelas():
    """Lê os CSVs de resultados para montar as tabelas (Figuras 1 e 4)."""
    import csv

    with open(RAIZ / "resultados" / "resumo.csv", encoding="utf-8") as f:
        resumo = {(int(r["n"]), r["w"]): r for r in csv.DictReader(f)}
    with open(RAIZ / "resultados" / "memoria.csv", encoding="utf-8") as f:
        memoria = list(csv.DictReader(f))
    return resumo, memoria


def num_br(x, casas):
    return f"{x:,.{casas}f}".replace(",", "X").replace(".", ",").replace("X", ".")


def fmt_bytes(b):
    for unidade, fator in (("GB", 1e9), ("MB", 1e6), ("KB", 1e3)):
        if b >= fator:
            return f"{num_br(b / fator, 1)} {unidade}"
    return f"{b} B"


def montar():
    resumo, memoria = ler_tabelas()
    ns = [100, 1000, 10000, 100000]
    ws = [""] + [f"{1.0 + 0.1 * j:.1f}" for j in range(11)]

    rel = Relatorio()
    rel.titulo(TITULO)
    for nome, matricula in AUTORES:
        rel.subtitulo(f"{nome} – {matricula}")

    rel.secao("Introdução")
    for t in INTRODUCAO:
        rel.par(t)

    rel.secao("Desenvolvimento")
    for t in DESENVOLVIMENTO_1:
        rel.par(t)
    rel.codigo(CODIGO_SSOR)
    for t in DESENVOLVIMENTO_2:
        rel.par(t)

    rel.secao("Resultados e Análise")
    for t in RESULTADOS_1:
        rel.par(t)

    cab1 = ["*w*"] + sum([[f"*n* = {num_br(n, 0)}", None] for n in ns], [])
    cab2 = [""] + ["it.", "ms"] * len(ns)
    linhas = [cab1, cab2]
    for w in ws:
        rotulo = "sem pré-cond." if w == "" else w.replace(".", ",")
        linha = [rotulo]
        for n in ns:
            r = resumo[(n, w)]
            it = r["iteracoes"] + ("" if r["convergiu"] == "True" else "*")
            ms = float(r["tempo_s"]) * 1e3
            linha += [it, num_br(ms, 2 if ms < 10 else 1 if ms < 1000 else 0)]
        linhas.append(linha)
    for i in range(len(cab1)):
        if cab1[i] is None:
            cab1[i] = ""
    rel.tabela(linhas, LEGENDA_TABELA, [2.4] + [1.4, 1.6] * 4, cabecalhos=2,
               mesclar=[(0, 1 + 2 * k, 2 + 2 * k) for k in range(4)])
    for t in RESULTADOS_1B:
        rel.par(t)
    rel.figura(GRAFICOS / "relatorio_comparacao.png", LEGENDA_COMPARACAO)

    for t in RESULTADOS_2:
        rel.par(t)
    rel.figura(GRAFICOS / "relatorio_convergencia.png", LEGENDA_CONVERGENCIA)
    for t in RESULTADOS_3:
        rel.par(t)
    rel.figura(GRAFICOS / "relatorio_custo.png", LEGENDA_CUSTO)
    for t in RESULTADOS_4:
        rel.par(t)

    linhas_mem = [["*n*", "nnz", "valores", "índices", "ponteiros", "esparsa", "densa", "densa/esparsa"]]
    for m in memoria:
        linhas_mem.append([
            num_br(int(m["n"]), 0), num_br(int(m["nnz"]), 0),
            fmt_bytes(int(m["bytes_valores"])), fmt_bytes(int(m["bytes_indices"])),
            fmt_bytes(int(m["bytes_ponteiros_linha"])), f"**{fmt_bytes(int(m['bytes_esparsa_total']))}**",
            f"**{fmt_bytes(int(m['bytes_densa']))}**", num_br(float(m["razao_densa_esparsa"]), 0) + "×",
        ])
    rel.tabela(linhas_mem, LEGENDA_MEMORIA, [1.6, 1.5, 1.7, 1.7, 1.7, 1.8, 1.8, 2.2])

    rel.secao("Conclusão")
    for t in CONCLUSAO:
        rel.par(t)

    rel.secao("Referência")
    rel.referencias(REFERENCIAS)

    rel.salvar(SAIDA_DOCX)
    print(f"DOCX: {SAIDA_DOCX}")


def exportar_pdf():
    """Exporta o DOCX para PDF com o Word (COM, via PowerShell) ou, na falta dele, o LibreOffice."""
    if sys.platform == "win32":
        script = (
            "$w = New-Object -ComObject Word.Application; $w.Visible = $false; $w.DisplayAlerts = 0;"
            "try { $d = $w.Documents.Open($env:REL_DOCX, $false, $true);"
            "      $d.SaveAs2($env:REL_PDF, 17); $d.Close($false) } finally { $w.Quit() }"
        )
        env = dict(os.environ, REL_DOCX=str(SAIDA_DOCX), REL_PDF=str(SAIDA_PDF))
        r = subprocess.run(["powershell", "-NoProfile", "-Command", script], env=env,
                           capture_output=True, text=True, timeout=180)
        if r.returncode == 0 and SAIDA_PDF.exists():
            return True
        print("Word indisponível:", r.stderr.strip()[:300])
    soffice = shutil.which("soffice") or shutil.which("libreoffice")
    if soffice:
        subprocess.run([soffice, "--headless", "--convert-to", "pdf", "--outdir", str(SAIDA_PDF.parent),
                        str(SAIDA_DOCX)], check=True, timeout=180)
        return True
    print("Sem Word nem LibreOffice: abra o .docx e exporte para PDF manualmente.")
    return False


def main():
    montar()
    if exportar_pdf():
        try:
            import pypdfium2 as pdfium

            paginas = len(pdfium.PdfDocument(str(SAIDA_PDF)))
            aviso = "" if 4 <= paginas <= 6 else "  <-- ATENÇÃO: o template pede de 4 a 6 páginas"
            print(f"PDF:  {SAIDA_PDF} ({paginas} páginas){aviso}")
        except ImportError:
            print(f"PDF:  {SAIDA_PDF}")
    if any(m == "XXXXXXX" for _, m in AUTORES):
        print("Lembrete: preencher as matrículas em AUTORES (tools/gerar_relatorio.py).")


if __name__ == "__main__":
    main()
