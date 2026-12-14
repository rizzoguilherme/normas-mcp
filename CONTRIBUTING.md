# Como contribuir

Issues e pull requests são bem-vindos, principalmente de quem usa normas no trabalho e achou uma citação errada.

## Preparar

```bash
git clone https://github.com/rizzoguilherme/normas-mcp
cd normas-mcp
uv sync
uvx pre-commit install      # opcional: ruff e gitleaks antes de cada commit
uv run pytest -q
```

## Regras

- Teste primeiro. Bug de divisão em seções ou de busca entra com um teste que falha antes da correção (`tests/test_normas.py` tem vários exemplos com texto fictício).
- Mudou a busca ou a divisão em seções? Rode `avaliacao/avaliar.py` antes e depois e coloque os dois números no PR. Mudança que piora o acerto precisa de um bom motivo.
- Não acrescente pergunta ao `avaliacao/perguntas.csv` depois de ver o resultado dela. Gabarito escrito olhando a resposta infla o número.
- Testes usam só documentos fictícios gerados no próprio teste. Nada de PDF real em `tests/`.
- Sem dependência nova sem conversa antes. O projeto roda sem GPU e sem chave de API, e é para continuar assim.

## Coleções

Uma coleção nova em `colecoes/` precisa ser pública e de livre reprodução (lei, decreto e outros atos oficiais, ou manual publicado pelo órgão). PDFs não entram no git: use um script que baixa, como `colecoes/publicas/baixar.py`, ou texto já extraído com as marcas `<!-- page: N -->`. Antes de enviar, procure dados pessoais (CPF, e-mail, telefone) e mascare.
