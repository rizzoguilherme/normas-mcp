# normas-mcp

Pergunte às suas normas em PDF e receba a resposta com **documento, edição, seção e página**.

Feito para quem trabalha com administração pública (tesouraria, licitações, contratos, SIAFI, conformidade) e vive procurando "em que página do manual está isso". Funciona com qualquer pasta de PDFs normativos: manuais, cadernos de orientação, instruções normativas, leis.

- **Tudo local.** Os PDFs e o índice ficam na sua máquina.
- **O Claude enxerga a página.** Tabela, quadro, tela do SIAFI ou fluxograma: o conector devolve a imagem da página citada.
- **Sem GPU, sem chave de API.** Busca por palavras com SQLite FTS5, tolerante a acentos.
- **Duas formas de uso:** linha de comando (`normas`) ou servidor MCP para Claude e outros assistentes.

## Instalação

```bash
uv tool install normas-mcp        # ou: pipx install normas-mcp
```

## Uso rápido

```bash
normas indexar ~/normas            # lê todos os PDFs da pasta (e subpastas)
normas buscar "prazo de recolhimento do DARF"
normas secao 42                    # texto completo de uma seção
normas pagina IN-05 12             # o que tem na página 12 do documento IN-05
normas imagem IN-05 12             # salva a página 12 como PNG
normas docs                        # documentos indexados
```

Exemplo de saída:

```text
[MFP-01 (MANUAL DE PAGAMENTOS, 2 Ed OUT 26), seção 2.1 Prazo do DARF, p. 3] seção_id=7
  … O «DARF» deve ser recolhido até o dia 20 do mês seguinte …
```

O índice fica em `~/.normas-mcp/indice.sqlite3` (mude com `--indice` ou a variável `NORMAS_INDICE`). Rodar `indexar` de novo só reprocessa PDFs que mudaram.

### Catálogo opcional

O código do documento é o nome do arquivo, e título e edição são detectados no próprio PDF. Para corrigir, crie `catalogo.csv` na pasta:

```csv
arquivo,codigo,titulo,edicao,pdf
manual-pagamentos.pdf,MFP-01,Manual de Pagamentos,2ª Ed OUT 2026,
textos/in-05.md,IN-05,Instrução Normativa 5,3ª Ed,pdfs/IN 05 original.pdf
```

`arquivo` aceita PDF, `.md` ou `.txt` (marque as páginas com `<!-- page: N -->`). A coluna `pdf` é opcional: aponta o PDF original de um texto, para o Claude poder ver a página. Um PDF com o mesmo nome do `.md`, na mesma pasta, é achado sozinho.

## Coleções prontas

- `colecoes/publicas/`: Lei 14.133/2021, Lei 4.320/1964, LRF (LC 101/2000), Decreto 93.872/1986 e Decreto 6.370/2008, baixadas do texto atualizado da Câmara dos Deputados:

  ```bash
  python colecoes/publicas/baixar.py && normas indexar colecoes/publicas
  ```

- `colecoes/sef/`: 48 Cadernos de Orientação aos Agentes da Administração (Exército Brasileiro/SEF) já em texto. Veja o README da pasta.

Leis e decretos são citados por artigo (`seção Art. 75`); manuais, por seção numerada (`seção 4.1`).

## Servidor MCP

Ferramentas expostas: `listar_documentos`, `buscar`, `ler_secao`, `ler_pagina` e `ver_pagina` (imagem da página do PDF original). Cada resultado traz o campo `citacao`.

Claude Desktop / Claude Code (`claude_desktop_config.json` ou `.mcp.json`):

```json
{
  "mcpServers": {
    "normas": { "command": "normas-mcp" }
  }
}
```

Com índice em outro lugar: `"args": ["/caminho/indice.sqlite3"]`.

## Limitações atuais

- PDF escaneado (imagem) precisa de OCR antes; o indexador avisa quando não encontra texto.
- Seções são detectadas por títulos numerados (`2.`, `2.1`, `4.2.3`) ou por artigo nas leis. Documentos sem nenhum dos dois viram uma seção só, mas a página continua certa.
- `ver_pagina` precisa do PDF original; texto puro sem PDF não tem imagem.
- Busca por palavras, não por sentido. Busca semântica (embeddings) está no roteiro.

## Desenvolvimento

```bash
uv sync
uv run pytest
```

Os testes geram um PDF fictício e não dependem das coleções.

## Licença

MIT
