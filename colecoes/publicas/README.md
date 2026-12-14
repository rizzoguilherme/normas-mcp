# Coleção pública: legislação federal de execução orçamentária e financeira

`fontes.csv` lista as normas e os links do texto atualizado na Câmara dos Deputados. Leis e decretos são de domínio público (Lei 9.610/1998, art. 8º, IV).

```bash
python colecoes/publicas/baixar.py   # baixa os PDFs para pdfs/ e escreve catalogo.csv
normas indexar colecoes/publicas
```

A edição na citação mostra a data em que o texto foi baixado. Rode de novo para atualizar. Para incluir outra norma, acrescente uma linha em `fontes.csv`.
