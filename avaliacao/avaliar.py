"""Mede se a busca acha a seção certa para perguntas escritas à mão.

Uso:
    uv run python avaliacao/avaliar.py --indice CAMINHO [--detalhe]

Cada linha de perguntas.csv traz a pergunta e uma ou mais respostas aceitas,
separadas por ';', no formato CODIGO|SECAO. Acerta quem tiver, entre os k
primeiros resultados, o documento CODIGO numa seção que começa por SECAO
("4.1" aceita "4.1 Limites..." e "4.1.2 ...", não "4.10"). SECAO vazia aceita
qualquer seção do documento.
"""

from __future__ import annotations

import argparse
import csv
import sys
from pathlib import Path

from normas_mcp.busca import Indice

AQUI = Path(__file__).parent
KS = (1, 3, 5)


def casa(resultado, codigo: str, secao: str) -> bool:
    if resultado.documento != codigo:
        return False
    if not secao:
        return True
    s = resultado.secao
    return s == secao or s.startswith(secao + " ") or s.startswith(secao + ".")


def posicao(resultados, aceitas) -> int | None:
    for i, r in enumerate(resultados, 1):
        if any(casa(r, c, s) for c, s in aceitas):
            return i
    return None


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--indice", required=True)
    ap.add_argument("--perguntas", default=AQUI / "perguntas.csv")
    ap.add_argument("--detalhe", action="store_true", help="mostra cada pergunta e onde acertou")
    a = ap.parse_args(argv)

    idx = Indice(a.indice)
    linhas = list(csv.DictReader(open(a.perguntas, encoding="utf-8")))
    acertos = dict.fromkeys(KS, 0)
    rr = 0.0
    for ln in linhas:
        aceitas = [tuple(x.split("|", 1)) for x in ln["esperado"].split(";")]
        res = idx.buscar(ln["pergunta"], limite=max(KS))
        pos = posicao(res, aceitas)
        for k in KS:
            acertos[k] += pos is not None and pos <= k
        rr += 1 / pos if pos else 0
        if a.detalhe:
            marca = f"#{pos}" if pos else "--"
            topo = res[0].citacao if res else "(nada)"
            print(f"{marca:>3}  {ln['pergunta']}\n       1º: {topo}")

    n = len(linhas)
    print(f"{n} perguntas")
    for k in KS:
        print(f"acerto@{k}: {acertos[k]}/{n} ({acertos[k] / n:.0%})")
    print(f"MRR@{max(KS)}: {rr / n:.2f}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
