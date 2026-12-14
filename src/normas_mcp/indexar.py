"""Lê uma pasta de PDFs e grava um índice SQLite com seções, trechos e busca FTS5."""

from __future__ import annotations

import csv
import hashlib
import re
import shutil
import sqlite3
import subprocess
import tempfile
from dataclasses import dataclass, field
from datetime import datetime, timezone
from pathlib import Path

from pypdf import PdfReader

from .texto import achar_edicao, artigo, limpar_linha, linha_de_sumario, metadados_do_nome, titulo_secao

ESQUEMA = """
CREATE TABLE IF NOT EXISTS documentos(
  codigo TEXT PRIMARY KEY, titulo TEXT, edicao TEXT, arquivo TEXT,
  paginas INTEGER, sha256 TEXT, indexado_em TEXT, pdf TEXT);
CREATE TABLE IF NOT EXISTS secoes(
  id INTEGER PRIMARY KEY, codigo TEXT, titulo TEXT,
  pagina_ini INTEGER, pagina_fim INTEGER, texto TEXT);
CREATE TABLE IF NOT EXISTS trechos(
  id INTEGER PRIMARY KEY, secao_id INTEGER, codigo TEXT, titulo TEXT,
  pagina_ini INTEGER, pagina_fim INTEGER, texto TEXT);
CREATE INDEX IF NOT EXISTS idx_secoes_codigo ON secoes(codigo);
CREATE INDEX IF NOT EXISTS idx_trechos_codigo ON trechos(codigo);
CREATE VIRTUAL TABLE IF NOT EXISTS fts USING fts5(
  texto, titulo, codigo, content='trechos', content_rowid='id',
  tokenize='unicode61 remove_diacritics 2');
"""

TAMANHO_TRECHO = 1200  # caracteres, aproximado
EXTENSOES = {".pdf", ".md", ".txt"}
IGNORAR = {"readme.md", "readme.txt", "license.md", "changelog.md", "contributing.md"}  # documentação da pasta
_MARCA_PAGINA = re.compile(r"^\s*<!--\s*(?:page|p[áa]gina)\s*:?\s*(\d+)\s*-->\s*$", re.I | re.M)


@dataclass
class Secao:
    titulo: str
    pagina_ini: int
    linhas: list[tuple[int, str]] = field(default_factory=list)  # (página, linha)


def ler_catalogo(pasta: Path) -> dict[str, dict[str, str]]:
    """catalogo.csv opcional: arquivo,codigo,titulo,edicao[,pdf] (sobrescreve o que for detectado).
    'pdf' aponta, relativo à pasta, o PDF original de um .md/.txt (usado para ver a imagem da página)."""
    arq = pasta / "catalogo.csv"
    if not arq.exists():
        return {}
    with arq.open(encoding="utf-8-sig", newline="") as f:
        return {
            r["arquivo"].strip().replace("\\", "/"): {k: (v or "").strip() for k, v in r.items()}
            for r in csv.DictReader(f)
        }


def paginas_pdf(caminho: Path) -> tuple[list[str], str]:
    leitor = PdfReader(str(caminho))
    meta_titulo = ""
    try:
        meta_titulo = (leitor.metadata.title or "").strip() if leitor.metadata else ""
    except Exception:  # metadados quebrados não impedem a indexação
        pass
    return [(p.extract_text() or "") for p in leitor.pages], meta_titulo


def paginas_texto(caminho: Path) -> list[str]:
    """Markdown/texto já extraído (de OCR ou outra ferramenta). Páginas marcadas com
    `<!-- page: N -->` ou separadas por form feed; sem marcação vira uma página só."""
    bruto = caminho.read_text(encoding="utf-8", errors="replace")
    marcas = list(_MARCA_PAGINA.finditer(bruto))
    if marcas:
        paginas: dict[int, str] = {}
        for i, m in enumerate(marcas):
            fim = marcas[i + 1].start() if i + 1 < len(marcas) else len(bruto)
            paginas[int(m.group(1))] = paginas.get(int(m.group(1)), "") + bruto[m.end() : fim]
        return [paginas.get(n, "") for n in range(1, max(paginas) + 1)]
    return bruto.split("\f")


def ocr_pdf(caminho: Path, aviso=print) -> Path | None:
    """Roda ocrmypdf (se instalado) e devolve o PDF com camada de texto."""
    if not shutil.which("ocrmypdf"):
        aviso("aviso: instale ocrmypdf (com tesseract-ocr-por) para ler PDFs escaneados")
        return None
    saida = Path(tempfile.mkdtemp(prefix="normas-ocr-")) / caminho.name
    r = subprocess.run(
        ["ocrmypdf", "-q", "--skip-text", "-l", "por+eng", str(caminho), str(saida)], capture_output=True, text=True
    )
    if r.returncode != 0:
        aviso(f"aviso: OCR falhou em {caminho.name}: {r.stderr.strip()[:200]}")
        return None
    return saida


def _linhas_uteis(paginas: list[str]):
    for n, texto in enumerate(paginas, start=1):
        for linha in texto.splitlines():
            linha = limpar_linha(linha)
            if linha and not set(linha) <= set("-=*_|") and not linha_de_sumario(linha):
                yield n, linha


def eh_lei(paginas: list[str]) -> bool:
    """Lei/decreto: os artigos dominam. Caderno que só transcreve artigos continua por seção numerada."""
    arts = nums = 0
    for _, linha in _linhas_uteis(paginas):
        arts += artigo(linha) is not None
        nums += titulo_secao(linha) is not None
    return arts >= 3 and arts > 2 * nums


def dividir_secoes(paginas: list[str], titulo_doc: str) -> list[Secao]:
    secoes = [Secao(titulo=titulo_doc or "Início", pagina_ini=1)]
    por_artigo = eh_lei(paginas)
    for n, linha in _linhas_uteis(paginas):
        t = artigo(linha) if por_artigo else (titulo_secao(linha) or (None, None))[1]
        if t:
            secoes.append(Secao(titulo=t, pagina_ini=n))
        secoes[-1].linhas.append((n, linha))
    return [s for s in secoes if s.linhas]


def dividir_trechos(secao: Secao) -> list[tuple[int, int, str]]:
    trechos, atual, ini = [], [], None
    tamanho = 0
    for pag, linha in secao.linhas:
        if ini is None:
            ini = pag
        atual.append((pag, linha))
        tamanho += len(linha) + 1
        if tamanho >= TAMANHO_TRECHO:
            trechos.append((ini, pag, " ".join(t for _, t in atual)))
            atual, ini, tamanho = [], None, 0
    if atual:
        trechos.append((ini, atual[-1][0], " ".join(t for _, t in atual)))
    return trechos


def primeira_linha_util(paginas: list[str]) -> str:
    for texto in paginas[:2]:
        for linha in texto.splitlines():
            linha = limpar_linha(linha)
            if len(linha) >= 8 and any(c.isalpha() for c in linha):
                return linha[:160]
    return ""


def item_catalogo(catalogo: dict[str, dict[str, str]], arq: Path, pasta: Path) -> dict[str, str]:
    """Linha do catálogo pelo caminho relativo (textos/a.md) ou, se não houver, só pelo nome (a.md)."""
    rel = arq.relative_to(pasta).as_posix()
    return catalogo.get(rel) or catalogo.get(arq.name, {})


def achar_pdf(arq: Path, pasta: Path, cat: dict[str, str]) -> str:
    """PDF original do documento, para renderizar páginas: o próprio, o do catálogo ou um irmão com o mesmo nome."""
    if arq.suffix.lower() == ".pdf":
        return str(arq.resolve())
    candidatos = [pasta / cat["pdf"]] if cat.get("pdf") else []
    candidatos += [arq.with_suffix(".pdf"), arq.with_suffix(".PDF")]
    for c in candidatos:
        if c.is_file():
            return str(c.resolve())
    return ""


def _migrar(con: sqlite3.Connection) -> None:
    cols = {r[1] for r in con.execute("PRAGMA table_info(documentos)")}
    if "pdf" not in cols:
        con.execute("ALTER TABLE documentos ADD COLUMN pdf TEXT")


def indexar_pasta(pasta: str | Path, indice: str | Path, aviso=print, ocr: bool = False) -> dict[str, int]:
    pasta, indice = Path(pasta), Path(indice)
    indice.parent.mkdir(parents=True, exist_ok=True)
    catalogo = ler_catalogo(pasta)
    con = sqlite3.connect(indice)
    con.executescript(ESQUEMA)
    _migrar(con)
    total = {"documentos": 0, "secoes": 0, "trechos": 0, "pulados": 0}

    arquivos = sorted(p for p in pasta.rglob("*") if p.suffix.lower() in EXTENSOES and p.name.lower() not in IGNORAR)
    # PDF que já tem versão em texto (.md/.txt irmão ou citado no catálogo) só serve para imagem, não vira documento
    pdfs_de_apoio = {
        Path(achar_pdf(a, pasta, item_catalogo(catalogo, a, pasta))) for a in arquivos if a.suffix.lower() != ".pdf"
    }
    arquivos = [a for a in arquivos if a.resolve() not in pdfs_de_apoio]
    for arq in arquivos:
        dados = arq.read_bytes()
        sha = hashlib.sha256(dados).hexdigest()
        cat = item_catalogo(catalogo, arq, pasta)
        cod_nome, tit_nome, ed_nome = metadados_do_nome(arq.stem)
        codigo = cat.get("codigo") or cod_nome
        ja = con.execute("SELECT sha256 FROM documentos WHERE codigo=?", (codigo,)).fetchone()
        if ja and ja[0] == sha:
            total["pulados"] += 1
            continue
        meta_titulo = ""
        try:
            if arq.suffix.lower() == ".pdf":
                paginas, meta_titulo = paginas_pdf(arq)
                if ocr and sum(len(p.strip()) for p in paginas) < 50 * len(paginas):
                    com_texto = ocr_pdf(arq, aviso)
                    if com_texto:
                        paginas, _ = paginas_pdf(com_texto)
            else:
                paginas = paginas_texto(arq)
        except Exception as e:  # arquivo ilegível: avisa e segue
            aviso(f"aviso: não consegui ler {arq.name}: {e}")
            continue
        if not any(p.strip() for p in paginas):
            dica = "" if ocr else "; rode com --ocr"
            aviso(f"aviso: {arq.name} não tem texto (PDF escaneado?){dica}")
            continue
        titulo = cat.get("titulo") or tit_nome or meta_titulo or primeira_linha_util(paginas) or arq.stem
        edicao = cat.get("edicao") or achar_edicao("\n".join(paginas[:2])) or ed_nome

        # reindexação: apaga o que havia desse documento
        ids = [r[0] for r in con.execute("SELECT id FROM trechos WHERE codigo=?", (codigo,))]
        for i in ids:
            row = con.execute("SELECT texto,titulo,codigo FROM trechos WHERE id=?", (i,)).fetchone()
            con.execute("INSERT INTO fts(fts,rowid,texto,titulo,codigo) VALUES('delete',?,?,?,?)", (i, *row))
        con.execute("DELETE FROM trechos WHERE codigo=?", (codigo,))
        con.execute("DELETE FROM secoes WHERE codigo=?", (codigo,))

        for s in dividir_secoes(paginas, titulo):
            texto = "\n".join(t for _, t in s.linhas)
            cur = con.execute(
                "INSERT INTO secoes(codigo,titulo,pagina_ini,pagina_fim,texto) VALUES(?,?,?,?,?)",
                (codigo, s.titulo, s.pagina_ini, s.linhas[-1][0], texto),
            )
            total["secoes"] += 1
            for p1, p2, t in dividir_trechos(s):
                c = con.execute(
                    "INSERT INTO trechos(secao_id,codigo,titulo,pagina_ini,pagina_fim,texto) VALUES(?,?,?,?,?,?)",
                    (cur.lastrowid, codigo, s.titulo, p1, p2, t),
                )
                con.execute(
                    "INSERT INTO fts(rowid,texto,titulo,codigo) VALUES(?,?,?,?)", (c.lastrowid, t, s.titulo, codigo)
                )
                total["trechos"] += 1
        con.execute(
            "INSERT OR REPLACE INTO documentos(codigo,titulo,edicao,arquivo,paginas,sha256,indexado_em,pdf) "
            "VALUES(?,?,?,?,?,?,?,?)",
            (
                codigo,
                titulo,
                edicao,
                str(arq.relative_to(pasta)),
                len(paginas),
                sha,
                datetime.now(timezone.utc).isoformat(timespec="seconds"),
                achar_pdf(arq, pasta, cat),
            ),
        )
        total["documentos"] += 1
        con.commit()
    con.close()
    return total
