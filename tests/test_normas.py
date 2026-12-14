import json

from normas_mcp.busca import Indice
from normas_mcp.cli import main
from normas_mcp.indexar import indexar_pasta
from normas_mcp.texto import titulo_secao


def test_titulo_secao_ignora_sumario_e_frases():
    assert titulo_secao("2.1 Prazo do DARF") == ("2.1", "2.1 Prazo do DARF")
    assert titulo_secao("1. INTRODUÇÃO ........ 2") is None
    assert titulo_secao("20 de outubro, conforme o item anterior,") is None


def test_busca_cita_documento_edicao_secao_e_pagina(pasta_pdfs, tmp_path):
    indice = tmp_path / "i.sqlite3"
    total = indexar_pasta(pasta_pdfs, indice)
    assert total["documentos"] == 1

    res = Indice(indice).buscar("prazo para recolher o DARF")
    assert res, "deveria achar o trecho do DARF"
    top = res[0]
    assert top.documento == "MFP-01"
    assert top.secao == "2.1 Prazo do DARF"
    assert top.pagina_ini == 3
    assert top.edicao == "2ª Ed OUT 26"
    assert top.citacao == "MFP-01 (MANUAL FICTÍCIO DE PAGAMENTOS, 2ª Ed OUT 26), seção 2.1 Prazo do DARF, p. 3"


def test_ler_secao_e_pagina(pasta_pdfs, tmp_path):
    indice = tmp_path / "i.sqlite3"
    indexar_pasta(pasta_pdfs, indice)
    idx = Indice(indice)
    r = idx.buscar("pequeno vulto")[0]
    s = idx.secao(r.secao_id)
    assert "limites próprios" in s["texto"]
    assert "p. 3" in s["citacao"]
    assert any("1.1 Objetivo" == t["secao"] for t in idx.pagina("MFP-01", 2))


def test_reindexar_sem_mudanca_pula(pasta_pdfs, tmp_path):
    indice = tmp_path / "i.sqlite3"
    indexar_pasta(pasta_pdfs, indice)
    assert indexar_pasta(pasta_pdfs, indice)["pulados"] == 1
    assert len(Indice(indice).buscar("DARF")) >= 1  # sem duplicar nem perder trechos


def test_cli_json(pasta_pdfs, tmp_path, capsys):
    indice = str(tmp_path / "i.sqlite3")
    assert main(["--indice", indice, "indexar", str(pasta_pdfs)]) == 0
    capsys.readouterr()
    assert main(["--indice", indice, "--json", "buscar", "DARF"]) == 0
    dados = json.loads(capsys.readouterr().out)
    assert dados[0]["citacao"].startswith("MFP-01")


def test_nada_encontrado(pasta_pdfs, tmp_path):
    indice = tmp_path / "i.sqlite3"
    indexar_pasta(pasta_pdfs, indice)
    assert Indice(indice).buscar("criptomoeda blockchain") == []


def test_markdown_com_marcas_de_pagina(tmp_path):
    pasta = tmp_path / "md"
    pasta.mkdir()
    (pasta / "IN-07.md").write_text(
        "<!-- page: 1 -->\n# Instrução Fictícia de Diárias\n**3ª Edição** *(Outubro / 2026)*\n"
        "<!-- page: 2 -->\n## 4. CONCESSÃO DE DIÁRIAS\nA diária é paga antes do deslocamento.\n"
        "3) Realizar, no sistema, a conferência do bilhete.\n",
        encoding="utf-8",
    )
    indice = tmp_path / "i.sqlite3"
    indexar_pasta(pasta, indice)
    r = Indice(indice).buscar("diária deslocamento")[0]
    assert (r.documento, r.secao, r.pagina_ini) == ("IN-07", "4 CONCESSÃO DE DIÁRIAS", 2)
    assert r.edicao == "3ª Ed OUT 2026"


def test_metadados_do_nome():
    from normas_mcp.texto import metadados_do_nome

    assert metadados_do_nome("3.2 MANUAL DE DIÁRIAS 5Ed _ OUT 25.pdf - Drive") == (
        "3.2",
        "MANUAL DE DIÁRIAS",
        "5ª Ed OUT 25",
    )
    assert metadados_do_nome("IN 7 GESTÃO DE CONTRATOS_ 2 Ed_ OUT 26")[0] == "IN 7"
    assert metadados_do_nome("Guia_de_Compras_Locais")[0] == "Guia_de_Compras_Locais"


def test_sumario_fica_fora_da_busca(pasta_pdfs, tmp_path):
    indice = tmp_path / "i.sqlite3"
    indexar_pasta(pasta_pdfs, indice)
    assert all("....." not in r.trecho for r in Indice(indice).buscar("retenções"))


def test_lei_divide_por_artigo(tmp_path):
    pasta = tmp_path / "leis"
    pasta.mkdir()
    corpo = "\n".join(f"Art. {i}º Texto fictício do artigo {i} sobre pagamento." for i in range(1, 12))
    (pasta / "Lei-99.md").write_text(
        "<!-- page: 1 -->\nLEI FICTÍCIA Nº 99\nCAPÍTULO I\n"
        + corpo
        + "\n<!-- page: 2 -->\nArt. 75-A. Fica dispensada a licitação de prova.\nI - item um;\n",
        encoding="utf-8",
    )
    ind = tmp_path / "i.sqlite3"
    indexar_pasta(pasta, ind, aviso=lambda *_: None)
    r = Indice(ind).buscar("dispensada licitação")[0]
    assert (r.secao, r.pagina_ini) == ("Art. 75-A", 2)


def test_caderno_que_cita_artigos_mantem_secoes_numeradas(tmp_path):
    pasta = tmp_path / "cad"
    pasta.mkdir()
    citacoes = "\n".join(f"Art. {i}º Esta Portaria fixa limite {i}." for i in range(1, 4))
    secoes = "\n".join(f"{i}. TEMA {n}\nTexto do tema {n}." for i, n in enumerate("ABCDEFG", 1))
    (pasta / "CAD-1.md").write_text(
        "<!-- page: 1 -->\n" + secoes + "\n4.1 Limites de concessão\n" + citacoes, encoding="utf-8"
    )
    ind = tmp_path / "i.sqlite3"
    indexar_pasta(pasta, ind, aviso=lambda *_: None)
    assert Indice(ind).buscar("Portaria fixa limite")[0].secao == "4.1 Limites de concessão"


def test_busca_casa_variacoes_da_palavra(tmp_path):
    pasta = tmp_path / "v"
    pasta.mkdir()
    (pasta / "L-1.md").write_text(
        "<!-- page: 1 -->\n1. DISPENSAS\nÉ dispensável a licitação para valores baixos.\n", encoding="utf-8"
    )
    ind = tmp_path / "i.sqlite3"
    indexar_pasta(pasta, ind, aviso=lambda *_: None)
    assert Indice(ind).buscar("dispensa de licitações")


def test_readme_da_pasta_nao_vira_documento(tmp_path):
    pasta = tmp_path / "c"
    pasta.mkdir()
    (pasta / "README.md").write_text("# Coleção\nComo usar esta pasta.\n", encoding="utf-8")
    (pasta / "N-1.md").write_text("<!-- page: 1 -->\n1. TEMA\nTexto.\n", encoding="utf-8")
    ind = tmp_path / "i.sqlite3"
    indexar_pasta(pasta, ind, aviso=lambda *_: None)
    assert [d["codigo"] for d in Indice(ind).documentos()] == ["N-1"]


def test_sumario_em_tabela_markdown_nao_vira_secao():
    from normas_mcp.texto import linha_de_sumario

    assert linha_de_sumario("| 6.9 HABILITAÇÃO | 24 |")
    assert linha_de_sumario("6.9 HABILITAÇÃO | 24 |")
    assert not linha_de_sumario("| 33903052 | MATERIAL DE CARATER RESERVADO |")


def test_linha_de_tabela_e_item_de_lista_nao_viram_secao():
    assert titulo_secao("30 ABR (A-1) | SETOR/EQUIPE RESPONSÁVEL | CONSOLIDAÇÃO DO PCA |") is None
    assert titulo_secao("2 Clicar em NOVA PESQUISA.") is None
    assert titulo_secao("1 Edição: atualização da 5ª Edição para a 6ª Edição.") is None
    assert titulo_secao("1 FINALIDADE") == ("1", "1 FINALIDADE")
    assert titulo_secao("4.1.1 O SIAPE e ADMINISTRAÇÃO NO COMANDO DO EXÉRCITO.") is not None
    assert titulo_secao("6.10 Fase recursal e encerramento da licitação") is not None


def test_cada_secao_aparece_uma_vez_e_abre_espaco_para_outras(tmp_path):
    pasta = tmp_path / "d"
    pasta.mkdir()
    enchimento = "Texto de preenchimento do manual. " * 40  # passa de um trecho por página
    longa = "\n".join(f"<!-- page: {p} -->\nO diário de bordo registra a viagem {p}. {enchimento}" for p in range(2, 9))
    (pasta / "M-1.md").write_text(
        f"<!-- page: 1 -->\n1. DIÁRIO DE BORDO\n{longa}\n"
        "<!-- page: 9 -->\n2. VIAGENS\nCada viagem tem registro próprio.\n",
        encoding="utf-8",
    )
    ind = tmp_path / "i.sqlite3"
    indexar_pasta(pasta, ind, aviso=lambda *_: None)
    res = Indice(ind).buscar("registro da viagem", limite=5)
    secoes = [r.secao for r in res]
    assert len(secoes) == len(set(secoes))
    assert "2 VIAGENS" in secoes
