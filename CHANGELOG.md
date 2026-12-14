# Changelog

## Não lançado

- Linha de tabela e item de lista numerada não viram mais título de seção (68 falsas seções a menos nos cadernos SEF).
- Cada seção aparece uma vez por busca, com o melhor trecho dela.
- Sumário em tabela Markdown fica fora da busca; `README.md` da pasta não vira documento.
- Conjunto de avaliação com 44 perguntas (`avaliacao/`).
- CI com pytest em Python 3.10 a 3.13, ruff, gitleaks e semgrep.

## 0.1.0 (13/12/2026)

- Indexação de PDF, `.md` e `.txt` com seções numeradas e, em leis, divisão por artigo.
- Busca SQLite FTS5 sem acento e com radical simples, com citação de documento, edição, seção e página.
- CLI `normas` (`indexar`, `buscar`, `secao`, `pagina`, `imagem`, `docs`) e servidor MCP `normas-mcp`.
- `ver_pagina`: o Claude recebe a imagem da página do PDF original.
- OCR opcional com ocrmypdf (`--ocr`).
- Coleções: 5 leis e decretos federais e 48 cadernos da SEF.

## Roteiro

- Publicar no PyPI.
- Busca semântica (embeddings locais) somada à busca por palavras.
- Coleções novas: MCASP, macrofunções do SIAFI, normas de suprimento de fundos e diárias.
