"""Normalização de texto, detecção de títulos de seção e leitura de metadados do nome do arquivo."""

from __future__ import annotations

import re
import unicodedata

STOP = set(
    "a o e de da do das dos em no na nos nas para por com um uma os as que qual quais "
    "como quando onde é ser ao à se ou sobre the of and to in".split()
)

# "2.", "2.1", "4.2.3 Título" seguidos de texto que começa com letra (itens "3)" são listas, não seções)
_TITULO = re.compile(r"^(?P<num>\d{1,2}(?:\.\d{1,2}){0,4})\.?\s+(?P<nome>[A-Za-zÀ-ÿ“\"].{1,110})$")
_SUMARIO = re.compile(r"(\.{3,}|…{2,}|_{3,})\s*\d+\s*$|\s\d{1,3}\s*$")
_MARKDOWN = re.compile(r"^[#>\s*_|-]+|[*_]+$")
_EDICAO = re.compile(r"(\d{1,2})\s*[ªaº]?\s*Ed(?:i[çc][ãa]o)?\.?[\s\W_]{0,6}([A-Za-zÇç]{3,9})\.?[\s/]*(\d{2,4})", re.I)
_CODIGO = re.compile(r"^((?:[A-Za-z]{2,6}\s){0,2}[A-Za-z]{0,6}\.?\s?\d{1,3}(?:\.\d{1,3})*)(?=\s|$)")


def sem_acento(s: str) -> str:
    return unicodedata.normalize("NFKD", s).encode("ascii", "ignore").decode()


def limpar_linha(linha: str) -> str:
    """Tira marcação Markdown simples (#, >, **, listas) e espaços repetidos."""
    return " ".join(_MARKDOWN.sub("", linha.strip()).replace("**", "").split())


def linha_de_sumario(linha: str) -> bool:
    """Linha de sumário/índice ('2. RETENÇÕES ........ 3' ou '| 6.9 HABILITAÇÃO | 24 |'): fica fora da busca."""
    if re.search(r"(\.{4,}|…{2,}|_{4,})\s*\d+\s*$", linha):
        return True
    return bool(re.match(r"^\|?\s*\d{1,2}(\.\d{1,2})*\.?\s+\S.*\|\s*\d{1,3}\s*\|\s*$", linha))


def termos(consulta: str) -> list[str]:
    q = sem_acento(consulta).lower()
    return [w for w in re.findall(r"\w+", q) if w not in STOP and len(w) > 1]


def radical(termo: str) -> str:
    """Radical grosseiro para casar variações (dispensa/dispensável, licitação/licitações).
    Só encurta palavras longas e nunca abaixo de 5 letras; números ficam intactos."""
    if termo.isdigit() or len(termo) < 7:
        return termo
    return termo[: max(5, len(termo) - 2)]


_ARTIGO = re.compile(r"^Art\.\s*(\d{1,4}(?:\.\d{3})?)\s*[º°o]?\s*(-\s*[A-Z]{1,2})?\s*[.\-–]?\s+\S")


def artigo(linha: str) -> str | None:
    """'Art. 75-A. Fica…' -> 'Art. 75-A'. Para leis e decretos, que se citam por artigo."""
    m = _ARTIGO.match(limpar_linha(linha))
    if not m:
        return None
    return f"Art. {m.group(1)}" + (f"-{m.group(2).strip('- ')}" if m.group(2) else "")


def titulo_secao(linha: str) -> tuple[str, str] | None:
    """Devolve (número, título) se a linha parece título de seção, senão None."""
    linha = limpar_linha(linha)
    m = _TITULO.match(linha)
    if not m or _SUMARIO.search(linha):
        return None
    nome = m.group("nome").strip()
    if "|" in nome:  # linha de tabela
        return None
    num = m.group("num").rstrip(".")
    misto = any(c.islower() for c in nome)
    if "." not in num and misto and (nome.endswith(".") or ": " in nome):
        return None  # item de lista numerada ("2 Clicar em NOVA PESQUISA.")
    if len(nome.split()) > 14 or nome.endswith((",", ";", ":")) or ", " in nome[:25]:
        return None
    if not (nome[0].isupper() or nome[0] in '“"'):
        return None
    return m.group("num"), f"{m.group('num')} {nome}"


def achar_edicao(texto: str) -> str:
    m = _EDICAO.search(texto.replace("_", " "))
    return f"{m.group(1)}ª Ed {m.group(2).upper()[:3]} {m.group(3)}" if m else ""


def metadados_do_nome(stem: str) -> tuple[str, str, str]:
    """De '10.1 SUPRIMENTO DE FUNDOS 5Ed _ OUT 25' tira (código, título, edição).
    Campos não reconhecidos voltam vazios (o código cai no nome inteiro)."""
    nome = " ".join(stem.replace("_", " ").split(" - ")[0].split())
    m = _CODIGO.match(nome)
    codigo = m.group(1).strip() if m and len(m.group(1)) <= 12 else ""
    resto = nome[len(codigo) :].strip() if codigo else nome
    ed = _EDICAO.search(resto)
    titulo = resto[: ed.start()].strip(" -") if ed else ""
    if len(titulo.split()) < 2:
        titulo = ""
    return codigo or stem, titulo, achar_edicao(nome)
