# Avaliação da busca

`perguntas.csv` tem 44 perguntas e, para cada uma, as seções que respondem. `avaliar.py` roda a busca e conta em que posição a primeira resposta certa aparece.

```bash
uv run python avaliacao/avaliar.py --indice ~/.normas-mcp/indice.sqlite3 --detalhe
```

O índice precisa das duas coleções (`colecoes/sef` e `colecoes/publicas`).

## Formato

```csv
pergunta,esperado
quando a licitação é inexigível?,9.2|8.1;Lei 14.133/2021|Art. 74
```

`esperado` lista as respostas aceitas, separadas por `;`, no formato `CODIGO|SECAO`. A seção `4.1` aceita `4.1 Limites...` e subseções como `4.1.2`, mas não `4.10`. Seção vazia (`8.1|`) aceita qualquer seção do documento.

## Como as perguntas foram feitas

- Escrevi as perguntas do jeito que chegam na seção, sem copiar o título da seção quando dava.
- O gabarito foi definido antes da primeira medição. Os artigos de lei usados no gabarito foram conferidos no texto indexado.
- Depois de ver os erros não mudei o gabarito, mesmo quando o resultado errado também respondia a pergunta.

## Resultado em 13/12/2026

| Métrica | Resultado |
|---|---|
| acerto@1 | 24/44 (55%) |
| acerto@3 | 31/44 (70%) |
| acerto@5 | 33/44 (75%) |
| MRR@5 | 0,63 |

Antes de deduplicar por seção (cada seção aparece uma vez), o acerto@5 era 32/44.

## Onde erra

- Sinônimos que não aparecem no texto: "cartão corporativo" contra "CPGF".
- Perguntas genéricas ("como funciona o pregão?") em que outro caderno usa as mesmas palavras com mais frequência.
- Seções vizinhas: "o que o fiscal do contrato faz?" trouxe "8 Responsabilidades da unidade" antes de "7 Atribuições do gestor e dos fiscais".

Testei também subir seções cujo título casa com a pergunta. Ganhou uma pergunta no acerto@1 e duas no @5, dentro do que pode ser sorte com 44 perguntas, e ficou de fora.
