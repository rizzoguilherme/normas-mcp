"""Baixa as normas públicas listadas em fontes.csv (texto atualizado da Câmara dos Deputados)
e escreve o catalogo.csv. Depois: normas indexar colecoes/publicas

Uso: python colecoes/publicas/baixar.py
"""

import csv
import re
import sys
import urllib.request
from datetime import date
from pathlib import Path

AQUI = Path(__file__).parent


def nome_arquivo(codigo: str) -> str:
    return re.sub(r"[^A-Za-z0-9.]+", "-", codigo).strip("-") + ".pdf"


def main() -> int:
    (AQUI / "pdfs").mkdir(exist_ok=True)
    hoje = date.today().strftime("%d/%m/%Y")
    linhas, falhas = [], 0
    for f in csv.DictReader((AQUI / "fontes.csv").open(encoding="utf-8")):
        destino = AQUI / "pdfs" / nome_arquivo(f["codigo"])
        try:
            req = urllib.request.Request(f["url"], headers={"User-Agent": "normas-mcp"})
            with urllib.request.urlopen(req, timeout=120) as r:
                dados = r.read()
            if not dados.startswith(b"%PDF"):
                raise ValueError("a resposta não é PDF")
            destino.write_bytes(dados)
            print(f"ok  {f['codigo']} ({len(dados) // 1024} KB)")
        except Exception as e:
            falhas += 1
            print(f"ERRO {f['codigo']}: {e}", file=sys.stderr)
            if not destino.exists():
                continue
        linhas.append(
            {
                "arquivo": f"pdfs/{destino.name}",
                "codigo": f["codigo"],
                "titulo": f["titulo"],
                "edicao": f"compilado em {hoje}",
            }
        )
    with (AQUI / "catalogo.csv").open("w", encoding="utf-8", newline="") as saida:
        w = csv.DictWriter(saida, fieldnames=["arquivo", "codigo", "titulo", "edicao"])
        w.writeheader()
        w.writerows(linhas)
    print(f"{len(linhas)} normas prontas em {AQUI}; agora rode: normas indexar {AQUI}")
    return 1 if falhas else 0


if __name__ == "__main__":
    sys.exit(main())
