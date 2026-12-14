"""Gera um PDF fictício (sem conteúdo real de nenhum órgão) para os testes."""

import pytest
from fpdf import FPDF

PAGINAS = [
    [
        "MANUAL FICTÍCIO DE PAGAMENTOS",
        "2 Ed OUT 26",
        "",
        "SUMÁRIO",
        "1. INTRODUÇÃO ........ 2",
        "2. RETENÇÕES ........ 3",
    ],
    [
        "1. INTRODUÇÃO",
        "Este manual de exemplo descreve o fluxo de pagamento de notas fiscais.",
        "1.1 Objetivo",
        "Orientar o setor financeiro sobre liquidação e pagamento.",
    ],
    [
        "2. RETENÇÕES",
        "Toda nota fiscal sujeita a retenção gera um DARF no momento do pagamento.",
        "2.1 Prazo do DARF",
        "O DARF deve ser recolhido até o dia 20 do mês seguinte ao fato gerador.",
        "2.2 Suprimento de fundos",
        "Despesas de pequeno vulto seguem limites próprios.",
    ],
]


@pytest.fixture
def pasta_pdfs(tmp_path):
    pdf = FPDF()
    pdf.set_font("Helvetica", size=11)
    for linhas in PAGINAS:
        pdf.add_page()
        for linha in linhas:
            pdf.cell(0, 8, linha, new_x="LMARGIN", new_y="NEXT")
    pasta = tmp_path / "pdfs"
    pasta.mkdir()
    pdf.output(str(pasta / "MFP-01.pdf"))
    return pasta
