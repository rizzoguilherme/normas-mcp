"""Ver página: o Claude recebe a imagem da página citada (tabelas, telas, fluxogramas)."""

import shutil

import pytest

from normas_mcp.busca import Indice
from normas_mcp.cli import main
from normas_mcp.indexar import indexar_pasta

PNG = b"\x89PNG\r\n\x1a\n"


def test_imagem_da_pagina_de_pdf(pasta_pdfs, tmp_path):
    indexar_pasta(pasta_pdfs, tmp_path / "i.sqlite3", aviso=lambda *_: None)
    png, citacao = Indice(tmp_path / "i.sqlite3").imagem_pagina("MFP-01", 3)
    assert png.startswith(PNG)
    assert citacao == "MFP-01 (MANUAL FICTÍCIO DE PAGAMENTOS, 2ª Ed OUT 26), p. 3"


def test_imagem_de_markdown_usa_pdf_irmao(pasta_pdfs, tmp_path):
    pasta = tmp_path / "md"
    pasta.mkdir()
    (pasta / "MFP-01.md").write_text(
        "<!-- page: 1 -->\nMANUAL\n<!-- page: 2 -->\n1. INTRODUÇÃO\nTexto.\n", encoding="utf-8"
    )
    shutil.copy(pasta_pdfs / "MFP-01.pdf", pasta / "MFP-01.pdf")
    (pasta / "catalogo.csv").write_text(
        "arquivo,codigo,titulo,edicao\nMFP-01.md,MFP-01,MANUAL,1ª Ed\n", encoding="utf-8"
    )
    indexar_pasta(pasta, tmp_path / "i.sqlite3", aviso=lambda *_: None)
    idx = Indice(tmp_path / "i.sqlite3")
    assert len(idx.documentos()) == 1  # o PDF irmão não vira documento duplicado
    png, _ = idx.imagem_pagina("MFP-01", 2)
    assert png.startswith(PNG)


def test_imagem_sem_pdf_ou_pagina_invalida(tmp_path, pasta_pdfs):
    pasta = tmp_path / "so-md"
    pasta.mkdir()
    (pasta / "IN-07.md").write_text("<!-- page: 1 -->\n1. TEXTO\nAlgo.\n", encoding="utf-8")
    indexar_pasta(pasta, tmp_path / "a.sqlite3", aviso=lambda *_: None)
    with pytest.raises(LookupError, match="sem PDF"):
        Indice(tmp_path / "a.sqlite3").imagem_pagina("IN-07", 1)
    indexar_pasta(pasta_pdfs, tmp_path / "b.sqlite3", aviso=lambda *_: None)
    with pytest.raises(LookupError, match="página 9"):
        Indice(tmp_path / "b.sqlite3").imagem_pagina("MFP-01", 9)


def test_jpeg_para_o_mcp(pasta_pdfs, tmp_path):
    indexar_pasta(pasta_pdfs, tmp_path / "i.sqlite3", aviso=lambda *_: None)
    jpg, _ = Indice(tmp_path / "i.sqlite3").imagem_pagina("MFP-01", 1, largura=1200, formato="jpeg")
    assert jpg.startswith(b"\xff\xd8")


def test_cli_imagem_grava_png(pasta_pdfs, tmp_path):
    ind = tmp_path / "i.sqlite3"
    indexar_pasta(pasta_pdfs, ind, aviso=lambda *_: None)
    saida = tmp_path / "p3.png"
    assert main(["--indice", str(ind), "imagem", "MFP-01", "3", "-o", str(saida)]) == 0
    assert saida.read_bytes().startswith(PNG)


def test_catalogo_com_subpastas(pasta_pdfs, tmp_path):
    pasta = tmp_path / "colecao"
    (pasta / "textos").mkdir(parents=True)
    (pasta / "pdfs").mkdir()
    (pasta / "textos" / "a.md").write_text("<!-- page: 1 -->\n1. TEXTO\nAlgo.\n", encoding="utf-8")
    shutil.copy(pasta_pdfs / "MFP-01.pdf", pasta / "pdfs" / "Manual X 2 Ed.pdf")
    (pasta / "catalogo.csv").write_text(
        "arquivo,codigo,titulo,edicao,pdf\ntextos/a.md,MX,MANUAL X,2ª Ed,pdfs/Manual X 2 Ed.pdf\n", encoding="utf-8"
    )
    indexar_pasta(pasta, tmp_path / "i.sqlite3", aviso=lambda *_: None)
    idx = Indice(tmp_path / "i.sqlite3")
    assert [d["codigo"] for d in idx.documentos()] == ["MX"]
    assert idx.imagem_pagina("MX", 1)[1] == "MX (MANUAL X, 2ª Ed), p. 1"
