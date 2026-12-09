"""Gera docs/relatorio.pdf a partir de docs/relatorio.md.

Uso:  python tools/gerar_pdf.py

Converte o Markdown em HTML (pacote `markdown`) e imprime em PDF com o Chrome ou o Edge
em modo headless. Requer: pip install markdown, e Chrome ou Edge instalados.
A nota "Versão para revisão" do topo do .md é removida no PDF.
"""

import os
import re
import shutil
import subprocess
import sys
from pathlib import Path

import markdown

RAIZ = Path(__file__).resolve().parent.parent
ORIGEM = RAIZ / "docs" / "relatorio.md"
HTML = RAIZ / "docs" / "_relatorio.html"  # temporário, no mesmo diretório para ../graficos funcionar
SAIDA = RAIZ / "docs" / "relatorio.pdf"

NAVEGADORES = [
    r"C:\Program Files\Google\Chrome\Application\chrome.exe",
    r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe",
    r"C:\Program Files\Microsoft\Edge\Application\msedge.exe",
    "google-chrome", "chromium", "chromium-browser", "microsoft-edge",
]

CSS = """
@page { size: A4; margin: 2cm 2cm 2.2cm 2cm; }
html { font-family: "Cambria", "Georgia", "Times New Roman", serif; font-size: 10.5pt; color: #191919; }
body { line-height: 1.45; margin: 0; }
h1 { font-size: 18pt; text-align: center; margin: 0 0 4pt; line-height: 1.2; }
h1 + p { text-align: center; margin-top: 2pt; color: #444; }
h2 { font-size: 13.5pt; margin: 18pt 0 6pt; border-bottom: 1px solid #ccc; padding-bottom: 2pt;
     break-after: avoid; }
h3 { font-size: 11.5pt; margin: 12pt 0 4pt; break-after: avoid; }
p { margin: 5pt 0; text-align: justify; hyphens: auto; }
ul, ol { margin: 4pt 0 6pt; padding-left: 20pt; }
li { margin: 2pt 0; }
table { border-collapse: collapse; margin: 6pt auto 10pt; font-size: 9pt; break-inside: avoid; }
th, td { border-top: 1px solid #ccc; border-bottom: 1px solid #ccc; padding: 2.5pt 7pt; }
th { background: #f2f2f2; font-weight: bold; }
p.legenda { text-align: center; font-weight: bold; font-size: 9.5pt; margin-top: 10pt; break-after: avoid; }
sub, sup { font-size: 0.75em; line-height: 0; }
pre { background: #f6f6f6; border: 1px solid #e2e2e2; border-radius: 3px; padding: 6pt 9pt;
      font-size: 8.6pt; line-height: 1.35; break-inside: avoid; white-space: pre-wrap; }
code { font-family: "Consolas", "DejaVu Sans Mono", monospace; font-size: 0.9em; }
img { display: block; max-width: 92%; max-height: 11cm; margin: 6pt auto 12pt; break-inside: avoid; }
p:has(> img) { break-inside: avoid; }
"""


def localizar_navegador():
    for nav in NAVEGADORES:
        caminho = nav if os.path.isabs(nav) else shutil.which(nav)
        if caminho and Path(caminho).exists():
            return caminho
    sys.exit("Chrome/Edge não encontrado. Ajuste a lista NAVEGADORES em tools/gerar_pdf.py.")


ITEM_LISTA = re.compile(r"^\s*(?:[-*+]|\d+\.)\s")


def preparar(texto):
    """Ajustes para o pacote `markdown`, que é mais estrito que o GitHub.

    - insere linha em branco antes de listas que vêm logo após um parágrafo;
    - transforma "**Tabela N — …**" sozinha na linha em legenda centralizada.
    """
    saida, em_codigo, anterior = [], False, ""
    for linha in texto.split("\n"):
        if linha.startswith("```"):
            em_codigo = not em_codigo
        elif not em_codigo:
            m = re.fullmatch(r"\*\*(Tabela \d+ — .*)\*\*", linha.strip())
            if m:
                linha = f'<p class="legenda">{m.group(1)}</p>'
            elif ITEM_LISTA.match(linha) and anterior.strip() and not ITEM_LISTA.match(anterior) \
                    and not anterior.startswith((" ", "\t")):
                saida.append("")
        saida.append(linha)
        anterior = linha
    return "\n".join(saida)


def main():
    texto = ORIGEM.read_text(encoding="utf-8")
    # Remove a nota de revisão (bloco de citação logo após o cabeçalho).
    texto = re.sub(r"^> Versão para revisão.*?(?:\n>.*)*\n", "", texto, flags=re.M)
    texto = preparar(texto)

    corpo = markdown.markdown(texto, extensions=["tables", "fenced_code", "sane_lists"])
    HTML.write_text(
        f'<!DOCTYPE html><html lang="pt-BR"><head><meta charset="utf-8">'
        f"<title>Relatório INF1608</title><style>{CSS}</style></head><body>{corpo}</body></html>",
        encoding="utf-8",
    )

    try:
        subprocess.run(
            [localizar_navegador(), "--headless=new", "--disable-gpu", "--no-pdf-header-footer",
             f"--print-to-pdf={SAIDA}", HTML.as_uri()],
            check=True, capture_output=True, timeout=120,
        )
    finally:
        HTML.unlink(missing_ok=True)
    print(f"PDF gerado: {SAIDA}")


if __name__ == "__main__":
    main()
