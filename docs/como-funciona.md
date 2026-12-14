# Como funciona por dentro

O normas-mcp faz três coisas: lê documentos, divide em pedaços que dá para citar e busca nesses pedaços. Tudo fica num arquivo SQLite.

## 1. Leitura

| Entrada | Como lê | Página |
|---|---|---|
| PDF com texto | `pypdf`, página por página | a do próprio PDF |
| PDF escaneado | `ocrmypdf` antes (só com `--ocr`) | a do próprio PDF |
| `.md` ou `.txt` | texto puro | marcas `<!-- page: N -->`; sem marcas, quebra de página (`\f`) |

Arquivos `README`, `LICENSE`, `CHANGELOG` e `CONTRIBUTING` da pasta são ignorados. Cada arquivo guarda o hash SHA-256; rodar `normas indexar` de novo pula o que não mudou.

Código, título e edição vêm, nessa ordem de preferência, do `catalogo.csv`, do nome do arquivo (`10.1 SUPRIMENTO DE FUNDOS 5Ed _ OUT 25.pdf` vira código `10.1`, título `SUPRIMENTO DE FUNDOS`, edição `5Ed OUT 25`) e do texto das primeiras páginas.

## 2. Seções

A citação só vale se a seção estiver certa, então essa é a parte com mais regras (`src/normas_mcp/texto.py`):

- Título de seção é uma linha que começa com numeração (`4`, `4.1`, `9.3.2`) seguida de texto com letra maiúscula, com até 14 palavras.
- Não contam como título: linha de sumário (`2. RETENÇÕES ........ 3`, ou `| 6.9 HABILITAÇÃO | 24 |` em tabela), linha de tabela (`30 ABR (A-1) | SETOR | ... |`), item de lista numerada (`2 Clicar em NOVA PESQUISA.`) e frase que termina em vírgula ou ponto e vírgula.
- Documento em que os artigos dominam (3 ou mais artigos e mais que o dobro de títulos numerados) é tratado como lei: cada `Art. N` vira uma seção, inclusive `Art. 14-A`. Um caderno que só transcreve alguns artigos continua dividido pelos títulos dele.
- O texto antes do primeiro título fica numa seção com o nome do documento.

Cada seção é cortada em trechos de uns 1.200 caracteres, que guardam a página inicial e final.

## 3. Busca

O índice usa SQLite FTS5 com `unicode61 remove_diacritics 2`, então "licitacao" acha "licitação".

1. A pergunta perde palavras vazias (de, para, qual, como...) e acentos.
2. Palavras com 7 letras ou mais viram um radical simples: perdem as 2 últimas letras, sem ficar com menos de 5. Assim "licitações" e "licitação" casam, e "dispensável" casa com "dispensa".
3. Primeiro procura trechos com todas as palavras; se faltar resultado, completa com trechos que têm alguma delas.
4. A ordem é o BM25 do FTS5, com o título da seção valendo o dobro do texto.
5. Se o título de um documento tem duas ou mais palavras da pergunta, os dois melhores trechos dele sobem para o topo.
6. Cada seção aparece uma vez só, com o melhor trecho dela. Isso abre espaço para outras seções no lugar de repetir a mesma.

## 4. Citação

Todo resultado sai com o campo `citacao`:

```text
10.1 (SUPRIMENTO DE FUNDOS, 5Ed OUT 25), seção 4.1 Limites de concessão, p. 7
Lei 14.133/2021 (LEI DE LICITAÇÕES E CONTRATOS ADMINISTRATIVOS, compilado em 13/12/2026), seção Art. 75, p. 42
```

## 5. Imagem da página

`ver_pagina` e `normas imagem` acham o PDF original do documento (o próprio arquivo, a coluna `pdf` do catálogo ou um PDF com o mesmo nome do `.md`) e renderizam a página com `pypdfium2`. O servidor MCP manda JPEG com 1.200 px de largura, que fica em torno de 270 KB por página; a CLI salva PNG.

## Esquema do índice

| Tabela | Guarda |
|---|---|
| `documentos` | código, título, edição, arquivo, nº de páginas, SHA-256, PDF original |
| `secoes` | título, páginas e texto completo de cada seção |
| `trechos` | pedaços de cada seção com página inicial e final |
| `fts` | índice FTS5 sobre texto, título da seção e código |
