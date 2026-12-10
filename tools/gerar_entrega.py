"""Monta o arquivo de entrega para o EAD: entrega/INF1608_Projeto_CG_SSOR.zip

Uso:  python tools/gerar_entrega.py      (depois de python tools/gerar_relatorio.py)

Conteúdo do .zip (o enunciado pede o relatório em PDF + o código, num zip/7z/rar):

    relatorio_INF1608.pdf
    codigo/  src/, tests/, resultados/, graficos/, README.md, requirements.txt, pytest.ini

Só entram arquivos versionados no git (sem caches, .venv etc.). Ficam de fora o enunciado do
professor, o template e os documentos internos da equipe (docs/).
"""

import subprocess
import sys
import zipfile
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
RELATORIO = RAIZ / "docs" / "relatorio_INF1608.pdf"
SAIDA = RAIZ / "entrega" / "INF1608_Projeto_CG_SSOR.zip"
INCLUIR = ("src/", "tests/", "resultados/", "graficos/", "README.md", "requirements.txt", "pytest.ini")


def arquivos_versionados():
    saida = subprocess.run(["git", "ls-files"], cwd=RAIZ, capture_output=True, text=True, check=True).stdout
    return [a for a in saida.splitlines() if a.startswith(INCLUIR) and not a.endswith(".gitkeep")]


def main():
    if not RELATORIO.exists():
        sys.exit("Relatório não encontrado: rode antes  python tools/gerar_relatorio.py")
    if "XXXXXXX" in (RAIZ / "tools" / "gerar_relatorio.py").read_text(encoding="utf-8"):
        print("ATENÇÃO: as matrículas ainda não foram preenchidas em tools/gerar_relatorio.py")

    pendentes = subprocess.run(["git", "status", "--porcelain", "--", *INCLUIR], cwd=RAIZ,
                               capture_output=True, text=True).stdout.strip()
    if pendentes:
        print("ATENÇÃO: há alterações não commitadas nos arquivos de código; o zip usa o conteúdo atual "
              "do disco:\n" + pendentes)

    SAIDA.parent.mkdir(exist_ok=True)
    arquivos = arquivos_versionados()
    with zipfile.ZipFile(SAIDA, "w", zipfile.ZIP_DEFLATED) as z:
        z.write(RELATORIO, RELATORIO.name)
        for a in arquivos:
            z.write(RAIZ / a, f"codigo/{a}")
    print(f"{SAIDA}  ({SAIDA.stat().st_size / 1e6:.1f} MB, {len(arquivos) + 1} arquivos)")


if __name__ == "__main__":
    main()
