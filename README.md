<p align="center">
  <img src="assets/logo.svg" alt="normas-mcp" width="150">
</p>

<h1 align="center">normas-mcp</h1>

<p align="center">
  Pergunte às suas normas em PDF e receba a resposta com documento, edição, seção e página.<br>
  Funciona no terminal e como conector MCP para o Claude, que também consegue ver a página citada.
</p>

<p align="center">
  <img src="https://img.shields.io/badge/Python-3.10+-3776AB?logo=python&logoColor=white" alt="Python 3.10+">
  <img src="https://img.shields.io/badge/MCP-servidor-6E56CF" alt="MCP">
  <img src="https://img.shields.io/badge/busca-SQLite%20FTS5-003B57?logo=sqlite&logoColor=white" alt="SQLite FTS5">
  <img src="https://img.shields.io/badge/tests-pytest-0A9EDC?logo=pytest&logoColor=white" alt="pytest">
  <img src="https://img.shields.io/badge/lint-ruff-D7FF64?logo=ruff&logoColor=black" alt="ruff">
  <img src="https://img.shields.io/badge/licen%C3%A7a-MIT-green" alt="MIT">
</p>

<p align="center">
  <img src="assets/demo-cli.svg" alt="normas buscar devolve o art. 75 da Lei 14.133/2021, p. 42" width="720">
</p>

## Por que existe

Sou tesoureiro numa organização militar. Boa parte do dia é responder "onde está escrito isso?": limite de suprimento de fundos, prazo de restos a pagar, quando cabe dispensa de licitação. A resposta está em algum dos dezenas de cadernos de orientação e leis, mas achar a página certa toma tempo, e resposta de memória não serve para o processo.

O normas-mcp indexa uma pasta de normas e devolve cada trecho com a citação pronta para colar no despacho:

```text
[10.1 (SUPRIMENTO DE FUNDOS, 5Ed OUT 25), seção 4.1 Limites de concessão, p. 7]
```

Tudo roda na sua máquina, sem GPU e sem chave de API. Os PDFs e o índice não saem do computador.

## Como funciona

```mermaid
flowchart LR
    P[PDFs, .md ou .txt] --> I[normas indexar]
    I --> DB[(índice SQLite<br/>seções, trechos, páginas)]
    DB --> CLI[terminal<br/>normas buscar / secao / pagina / imagem]
    DB --> S[servidor normas-mcp]
    S -->|buscar, ler_secao| T[trecho com citação]
    S -->|ver_pagina| IMG[imagem da página<br/>do PDF original]
    T --> C[Claude]
    IMG --> C
```

- Cada documento é dividido em seções pelos títulos numerados (`4.1`, `9.3.2`). Leis e decretos são divididos por artigo (`Art. 75`, `Art. 14-A`). O sumário fica de fora da busca.
- A busca usa SQLite FTS5, ignora acentos e casa variações da palavra ("dispensa de licitações" acha "é dispensável a licitação").
- Quando a resposta está numa tabela, num fluxograma ou numa tela do SIAFI, o Claude chama `ver_pagina` e recebe a imagem da página do PDF original, não só o texto extraído.

<p align="center">
  <img src="assets/exemplo-ver-pagina.png" alt="Trecho da página 42 da Lei 14.133/2021, art. 75" width="640"><br>
  <sub>O que o Claude recebe de <code>ver_pagina("Lei 14.133/2021", 42)</code> (recorte).</sub>
</p>

## Peças

| Peça | O que faz | Onde |
|---|---|---|
| Indexador | Lê PDF, `.md` e `.txt`, acha seções ou artigos, grava o índice e só reprocessa o que mudou | `src/normas_mcp/indexar.py` |
| Leitura de texto | Títulos de seção, artigos, sumário, edição e código a partir do nome do arquivo | `src/normas_mcp/texto.py` |
| Busca | Consulta FTS5 com citação, leitura de seção e página, imagem da página | `src/normas_mcp/busca.py` |
| CLI | Comando `normas` | `src/normas_mcp/cli.py` |
| Servidor MCP | Comando `normas-mcp`, cinco ferramentas | `src/normas_mcp/server.py` |
| Coleções | Leis federais (baixadas da Câmara) e 48 cadernos da SEF já em texto | `colecoes/` |
| Avaliação | 44 perguntas com gabarito e o script que mede acerto | `avaliacao/` |

## Quanto acerta

Escrevi 44 perguntas do jeito que a gente pergunta no dia a dia ("quem não pode receber suprimento de fundos?", "despesa sem empenho prévio é permitida?") e marquei, antes de rodar, qual seção responde cada uma. O script conta se essa seção aparece entre os primeiros resultados.

| Métrica | Resultado |
|---|---|
| Seção certa em 1º lugar | 24 de 44 (55%) |
| Entre as 3 primeiras | 31 de 44 (70%) |
| Entre as 5 primeiras | 33 de 44 (75%) |
| MRR@5 | 0,63 |

Medido em 13/12/2026 com as duas coleções juntas (53 documentos, 2.691 seções).

Limites que vale saber:

- As perguntas são minhas e eu conheço os cadernos. Um conjunto feito por outra pessoa provavelmente daria número menor.
- O gabarito é estrito. Em "retenção de imposto no pagamento com suprimento de fundos" o 1º resultado foi a seção 9.5 Encargos e Retenções do caderno de suprimento, que também responde, mas conta como erro.
- A busca é por palavras. "Cartão corporativo" não acha "CPGF", e perguntas sem nenhuma palavra do texto erram. Busca semântica está no roteiro.

Para rodar: `uv run python avaliacao/avaliar.py --indice ~/.normas-mcp/indice.sqlite3 --detalhe`. Detalhes em [avaliacao/README.md](avaliacao/README.md).

## Instalar e usar

Ainda não está no PyPI. Instale direto do GitHub:

```bash
uv tool install git+https://github.com/rizzoguilherme/normas-mcp
# ou: pipx install git+https://github.com/rizzoguilherme/normas-mcp
```

```bash
normas indexar ~/normas            # lê os PDFs da pasta e das subpastas (--ocr para escaneados)
normas buscar "prazo de recolhimento do DARF"
normas secao 42                    # texto completo de uma seção (id que aparece na busca)
normas pagina IN-05 12             # o que tem na página 12 do documento IN-05
normas imagem IN-05 12             # salva a página 12 como PNG
normas docs                        # documentos indexados
```

O índice fica em `~/.normas-mcp/indice.sqlite3`. Mude com `--indice` ou com a variável `NORMAS_INDICE`. Rodar `indexar` de novo só reprocessa o que mudou.

### No Claude

Em `claude_desktop_config.json` (Claude Desktop) ou `.mcp.json` (Claude Code):

```json
{
  "mcpServers": {
    "normas": { "command": "normas-mcp" }
  }
}
```

Com o índice em outro lugar, acrescente `"args": ["/caminho/indice.sqlite3"]`. Passo a passo e as ferramentas em [docs/claude.md](docs/claude.md).

### Coleções prontas

- `colecoes/publicas/`: Lei 14.133/2021, Lei 4.320/1964, LRF (LC 101/2000), Decreto 93.872/1986 e Decreto 6.370/2008, no texto compilado da Câmara dos Deputados.

  ```bash
  python colecoes/publicas/baixar.py && normas indexar colecoes/publicas
  ```

- `colecoes/sef/`: 48 Cadernos de Orientação aos Agentes da Administração (Exército Brasileiro, SEF) já convertidos em texto, com as marcas de página. Veja [colecoes/sef/README.md](colecoes/sef/README.md).

### Seus próprios documentos

O código do documento vem do nome do arquivo, e título e edição são lidos do próprio PDF. Para corrigir, crie um `catalogo.csv` na pasta:

```csv
arquivo,codigo,titulo,edicao,pdf
manual-pagamentos.pdf,MFP-01,Manual de Pagamentos,2ª Ed OUT 2026,
textos/in-05.md,IN-05,Instrução Normativa 5,3ª Ed,pdfs/IN 05 original.pdf
```

`arquivo` aceita PDF, `.md` ou `.txt` (marque as páginas com `<!-- page: N -->`). A coluna `pdf` é opcional e aponta o PDF original de um texto, para o Claude poder ver a página. Um PDF com o mesmo nome do `.md`, na mesma pasta, é achado sem catálogo.

## O que ainda não faz

- PDF escaneado só entra com `normas indexar --ocr`, que precisa do [ocrmypdf](https://ocrmypdf.readthedocs.io) com o idioma português do Tesseract instalados. Sem isso, o indexador avisa e pula o arquivo.
- Documento sem títulos numerados nem artigos vira uma seção só. A página continua certa.
- `ver_pagina` precisa do PDF original. Texto puro sem PDF não tem imagem.
- Busca por sentido (embeddings) e publicação no PyPI estão no roteiro ([CHANGELOG.md](CHANGELOG.md)).

## Desenvolvimento

```bash
uv sync
uv run pytest -q
uv run ruff check . && uv run ruff format --check .
```

Os testes geram PDFs e textos fictícios e não dependem das coleções. O CI roda pytest em Python 3.10 a 3.13, ruff, gitleaks e semgrep. Como contribuir: [CONTRIBUTING.md](CONTRIBUTING.md). Regras para agentes de IA que mexem no código: [AGENTS.md](AGENTS.md).

## Documentos

- [docs/como-funciona.md](docs/como-funciona.md): indexação, divisão em seções, busca e citação por dentro
- [docs/claude.md](docs/claude.md): configurar no Claude Desktop e no Claude Code
- [avaliacao/README.md](avaliacao/README.md): como as perguntas foram feitas e como medir
- [CHANGELOG.md](CHANGELOG.md): versões e roteiro

## Licença

Código sob [MIT](LICENSE). As leis são atos oficiais e não têm proteção de direito autoral (Lei 9.610/1998, art. 8º, IV). Os cadernos da SEF são publicações oficiais; a versão que vale é sempre o PDF publicado pelo órgão.

<details>
<summary><b>English summary</b></summary>

normas-mcp searches a folder of regulations (PDF, Markdown or plain text) and returns every hit with a ready-to-paste citation: document code, edition, section or article, and page. It runs locally with SQLite FTS5, with no GPU and no API key, and works both as a CLI (`normas`) and as an MCP server (`normas-mcp`) for Claude.

- Documents are split by numbered headings; laws and decrees are split by article. Tables of contents are left out of the index.
- Search ignores accents and matches word variations, which matters in Portuguese legal text.
- The `ver_pagina` tool sends Claude an image of the cited page from the original PDF, so tables, flowcharts and system screenshots are read as they appear.
- Two collections ship with the repo: five Brazilian federal laws on public procurement and public finance, and 48 Brazilian Army finance guidance booklets already converted to text.
- On 44 hand-written questions with answers fixed before the run, the right section came first 55% of the time and in the top 5 75% of the time. I wrote the questions myself and know the material, so treat these numbers as an upper bound.

I'm the treasurer of a military unit in Brazil and built this for the questions I answer every week.

</details>
