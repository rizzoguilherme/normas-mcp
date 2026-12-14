"""Linha de comando: normas indexar | buscar | secao | pagina | docs | servidor."""

from __future__ import annotations

import argparse
import json
import sys

from .busca import INDICE_PADRAO, Indice
from .indexar import indexar_pasta


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(prog="normas", description="Busca em normas PDF com citação de seção e página.")
    ap.add_argument("--indice", default=str(INDICE_PADRAO), help=f"arquivo do índice (padrão: {INDICE_PADRAO})")
    ap.add_argument("--json", action="store_true", help="saída em JSON")
    sub = ap.add_subparsers(dest="cmd", required=True)

    p = sub.add_parser("indexar", help="indexa (ou atualiza) uma pasta de PDFs, .md ou .txt")
    p.add_argument("pasta")
    p.add_argument("--ocr", action="store_true", help="aplica OCR (ocrmypdf) em PDFs escaneados")
    p = sub.add_parser("buscar", help="busca trechos com citação")
    p.add_argument("pergunta")
    p.add_argument("--doc", help="limita a um documento (código)")
    p.add_argument("-n", type=int, default=8)
    p = sub.add_parser("secao", help="texto completo de uma seção")
    p.add_argument("id", type=int)
    p = sub.add_parser("pagina", help="trechos de uma página")
    p.add_argument("doc")
    p.add_argument("numero", type=int)
    p = sub.add_parser("imagem", help="salva a imagem (PNG) de uma página do PDF original")
    p.add_argument("doc")
    p.add_argument("numero", type=int)
    p.add_argument("-o", "--saida", help="arquivo PNG (padrão: <doc>-p<numero>.png)")
    sub.add_parser("docs", help="lista os documentos indexados")
    sub.add_parser("servidor", help="sobe o servidor MCP (stdio)")

    a = ap.parse_args(argv)

    if a.cmd == "indexar":
        t = indexar_pasta(a.pasta, a.indice, aviso=lambda m: print(m, file=sys.stderr), ocr=a.ocr)
        print(
            f"{t['documentos']} documentos indexados, {t['secoes']} seções, {t['trechos']} trechos "
            f"({t['pulados']} sem mudança). Índice: {a.indice}"
        )
        return 0
    if a.cmd == "servidor":
        from .server import main as servidor

        servidor(a.indice)
        return 0

    try:
        idx = Indice(a.indice)
    except FileNotFoundError as e:
        print(e, file=sys.stderr)
        return 2

    if a.cmd == "buscar":
        res = idx.buscar(a.pergunta, a.doc, a.n)
        if a.json:
            print(json.dumps([r.como_dict() for r in res], ensure_ascii=False, indent=2))
        elif not res:
            print("Nada encontrado. Tente sinônimos ou siglas.")
        for r in [] if a.json else res:
            print(f"[{r.citacao}] seção_id={r.secao_id}\n  {r.trecho}\n")
    elif a.cmd == "secao":
        s = idx.secao(a.id)
        print(
            json.dumps(s, ensure_ascii=False, indent=2)
            if a.json
            else (f"[{s['citacao']}]\n\n{s['texto']}" if s else "Seção não encontrada.")
        )
    elif a.cmd == "pagina":
        ps = idx.pagina(a.doc, a.numero)
        if a.json:
            print(json.dumps(ps, ensure_ascii=False, indent=2))
        else:
            for t in ps:
                print(f"--- {t['secao']} (seção_id={t['secao_id']})\n{t['texto']}\n")
    elif a.cmd == "imagem":
        try:
            png, citacao = idx.imagem_pagina(a.doc, a.numero)
        except LookupError as e:
            print(e, file=sys.stderr)
            return 1
        saida = a.saida or f"{a.doc}-p{a.numero}.png"
        with open(saida, "wb") as f:
            f.write(png)
        print(f"[{citacao}] imagem salva em {saida}")
    elif a.cmd == "docs":
        ds = idx.documentos()
        if a.json:
            print(json.dumps(ds, ensure_ascii=False, indent=2))
        for d in [] if a.json else ds:
            print(f"{d['codigo']}: {d['titulo']} {('(' + d['edicao'] + ')') if d['edicao'] else ''}, {d['paginas']} p.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
