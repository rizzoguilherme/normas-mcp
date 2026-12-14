"""Consultas ao índice. Toda resposta carrega a citação: documento, edição, seção e página."""

from __future__ import annotations

import io
import os
import sqlite3
from dataclasses import asdict, dataclass
from pathlib import Path

from .texto import radical, termos

INDICE_PADRAO = Path(os.environ.get("NORMAS_INDICE", Path.home() / ".normas-mcp" / "indice.sqlite3"))


@dataclass
class Resultado:
    documento: str
    titulo_documento: str
    edicao: str
    secao: str
    secao_id: int
    pagina_ini: int
    pagina_fim: int
    trecho: str

    @property
    def paginas(self) -> str:
        return (
            f"p. {self.pagina_ini}" if self.pagina_ini == self.pagina_fim else f"p. {self.pagina_ini}-{self.pagina_fim}"
        )

    @property
    def citacao(self) -> str:
        ed = f", {self.edicao}" if self.edicao else ""
        return f"{self.documento} ({self.titulo_documento}{ed}), seção {self.secao}, {self.paginas}"

    def como_dict(self) -> dict:
        d = asdict(self)
        d["citacao"] = self.citacao
        return d


class Indice:
    def __init__(self, caminho: str | Path = INDICE_PADRAO):
        caminho = Path(caminho)
        if not caminho.exists():
            raise FileNotFoundError(f"índice não encontrado em {caminho}; rode 'normas indexar <pasta>' antes")
        self.con = sqlite3.connect(f"file:{caminho}?mode=ro", uri=True)

    def documentos(self) -> list[dict]:
        cols = ("codigo", "titulo", "edicao", "arquivo", "paginas")
        linhas = self.con.execute(f"SELECT {','.join(cols)} FROM documentos ORDER BY codigo")
        return [dict(zip(cols, r, strict=True)) for r in linhas]

    def _consulta(self, expr: str, documento: str | None, limite: int) -> list[Resultado]:
        sql = (
            "SELECT t.codigo, d.titulo, d.edicao, t.titulo, t.secao_id, t.pagina_ini, t.pagina_fim, "
            "snippet(fts, 0, '«', '»', '…', 40) FROM fts JOIN trechos t ON t.id = fts.rowid "
            "JOIN documentos d ON d.codigo = t.codigo WHERE fts MATCH ?"
        )
        params: list = [expr]
        if documento:
            sql += " AND t.codigo = ?"
            params.append(documento)
        sql += " ORDER BY bm25(fts, 1.0, 2.0, 0.5) LIMIT ?"
        params.append(limite)
        return [Resultado(*r[:7], " ".join(r[7].split())) for r in self.con.execute(sql, params)]

    def buscar(self, pergunta: str, documento: str | None = None, limite: int = 8) -> list[Resultado]:
        ws = termos(pergunta)
        if not ws:
            return []
        raizes = [radical(w) for w in ws]
        todos = " AND ".join(f'"{w}"*' for w in raizes)
        algum = " OR ".join(f'"{w}"*' for w in raizes)
        res: list[Resultado] = []
        vistos: set[int] = set()
        folga = limite * 4  # trechos da mesma seção se repetem; busca mais para sobrar seções diferentes

        def junta(lista):
            for r in lista:
                if r.secao_id not in vistos:  # uma vez por seção: o melhor trecho dela
                    vistos.add(r.secao_id)
                    res.append(r)

        if not documento:  # documento cujo título casa com a pergunta sobe para o topo
            for d in self.documentos():
                tit = set(termos(d["titulo"]))
                if sum(any(x.startswith(w[:6]) for x in tit) for w in ws) >= 2:
                    junta(self._consulta(algum, d["codigo"], 2))
        junta(self._consulta(todos, documento, folga))
        if len(res) < limite:
            junta(self._consulta(algum, documento, folga))
        return res[:limite]

    def secao(self, secao_id: int) -> dict | None:
        r = self.con.execute(
            "SELECT s.codigo, d.titulo, d.edicao, s.titulo, s.pagina_ini, s.pagina_fim, s.texto "
            "FROM secoes s JOIN documentos d ON d.codigo = s.codigo WHERE s.id = ?",
            (secao_id,),
        ).fetchone()
        if not r:
            return None
        res = Resultado(r[0], r[1], r[2], r[3], secao_id, r[4], r[5], "")
        return {"citacao": res.citacao, "texto": r[6]}

    def imagem_pagina(
        self, documento: str, pagina: int, largura: int = 1400, formato: str = "png"
    ) -> tuple[bytes, str]:
        """Imagem (png ou jpeg) da página do PDF original e a citação.
        LookupError se não houver PDF ou a página não existir."""
        cols = {r[1] for r in self.con.execute("PRAGMA table_info(documentos)")}
        sel = "titulo, edicao, " + ("pdf" if "pdf" in cols else "''")
        r = self.con.execute(f"SELECT {sel} FROM documentos WHERE codigo = ?", (documento,)).fetchone()
        if not r:
            raise LookupError(f"documento {documento} não está no índice")
        titulo, edicao, pdf = r
        if not pdf or not Path(pdf).is_file():
            raise LookupError(
                f"{documento} está sem PDF original; ponha o PDF ao lado do texto "
                "ou na coluna 'pdf' do catalogo.csv e reindexe"
            )
        import pypdfium2 as pdfium

        doc = pdfium.PdfDocument(pdf)
        try:
            if not 1 <= pagina <= len(doc):
                raise LookupError(f"página {pagina} não existe em {documento} (tem {len(doc)})")
            pag = doc[pagina - 1]
            escala = largura / pag.get_width()
            img = pag.render(scale=escala).to_pil()
        finally:
            doc.close()
        buf = io.BytesIO()
        if formato == "jpeg":
            img.convert("RGB").save(buf, format="JPEG", quality=80, optimize=True)
        else:
            img.convert("RGB").save(buf, format="PNG", optimize=True)
        ed = f", {edicao}" if edicao else ""
        return buf.getvalue(), f"{documento} ({titulo}{ed}), p. {pagina}"

    def pagina(self, documento: str, pagina: int) -> list[dict]:
        return [
            {"secao_id": r[0], "secao": r[1], "texto": r[2]}
            for r in self.con.execute(
                "SELECT secao_id, titulo, texto FROM trechos WHERE codigo = ? AND ? BETWEEN pagina_ini AND pagina_fim",
                (documento, pagina),
            )
        ]
