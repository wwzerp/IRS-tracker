"""
exportador.py — Exportação de resultados para Excel e PDF
"""

import os
from datetime import datetime


# ──────────────────────────────────────────────────────────────
# Exportar para Excel
# ──────────────────────────────────────────────────────────────

def exportar_excel(resultado: dict, caminho_saida: str):
    """
    Gera um ficheiro Excel com 3 folhas:
      1. Resumo — totais e imposto estimado
      2. Mais-valias — cada operação de venda
      3. Dividendos — cada dividendo recebido
    """
    try:
        import openpyxl
        from openpyxl.styles import Font, PatternFill, Alignment, Border, Side
        from openpyxl.utils import get_column_letter
    except ImportError:
        raise ImportError("Instala openpyxl: pip install openpyxl")

    wb = openpyxl.Workbook()

    # Cores
    COR_CABECALHO  = "1a1a2e"
    COR_GANHO      = "d4edda"
    COR_PERDA      = "f8d7da"
    COR_NEUTRO     = "e8f4fd"
    COR_TITULO_TXT = "FFFFFF"

    def estilo_cabecalho(cell, cor_fundo=COR_CABECALHO):
        cell.font      = Font(bold=True, color=COR_TITULO_TXT, size=11)
        cell.fill      = PatternFill("solid", fgColor=cor_fundo)
        cell.alignment = Alignment(horizontal="center", vertical="center", wrap_text=True)

    def auto_largura(ws):
        for col in ws.columns:
            max_len = 0
            col_letter = get_column_letter(col[0].column)
            for cell in col:
                try:
                    if cell.value:
                        max_len = max(max_len, len(str(cell.value)))
                except:
                    pass
            ws.column_dimensions[col_letter].width = min(max_len + 4, 35)

    resumo     = resultado["resumo"]
    mais_valias = resultado["mais_valias"]
    dividendos = resultado["dividendos"]

    # ── Folha 1: Resumo ──────────────────────────────────────
    ws_res = wb.active
    ws_res.title = "Resumo"
    ws_res.row_dimensions[1].height = 40

    ws_res.append(["COFRE FISCAL — RESUMO " + str(resumo["ano"])])
    ws_res["A1"].font      = Font(bold=True, size=16, color="1a1a2e")
    ws_res["A1"].alignment = Alignment(horizontal="left", vertical="center")
    ws_res.merge_cells("A1:C1")
    ws_res.append([])

    dados_resumo = [
        ("Ano fiscal",              resumo["ano"]),
        ("N.º de operações",        resumo["n_operacoes"]),
        ("Total de ganhos",         f"€ {resumo['total_ganhos']:,.2f}"),
        ("Total de perdas",         f"€ {resumo['total_perdas']:,.2f}"),
        ("Saldo líquido (mais-valias)", f"€ {resumo['saldo_mais_valias']:,.2f}"),
        ("Total de dividendos",     f"€ {resumo['total_dividendos']:,.2f}"),
        ("Retenções na fonte",      f"€ {resumo['total_retencoes']:,.2f}"),
        ("Taxa IRS (tributação autónoma)", f"{resumo['taxa_irs']}%"),
        ("Imposto estimado (28%)",  f"€ {resumo['imposto_estimado']:,.2f}"),
    ]

    for label, valor in dados_resumo:
        ws_res.append([label, valor])
        row = ws_res.max_row
        ws_res[f"A{row}"].font      = Font(bold=True, size=11)
        ws_res[f"B{row}"].alignment = Alignment(horizontal="right")
        ws_res[f"B{row}"].font      = Font(size=11)

    ws_res.column_dimensions["A"].width = 35
    ws_res.column_dimensions["B"].width = 20
    ws_res.append([])
    ws_res.append(["Gerado em " + datetime.now().strftime("%d/%m/%Y %H:%M")])
    ws_res[f"A{ws_res.max_row}"].font = Font(italic=True, color="888888")

    # ── Folha 2: Mais-valias ─────────────────────────────────
    ws_mv = wb.create_sheet("Mais-Valias")
    cabecalhos = ["Data", "Ticker", "Quantidade", "Valor Venda (€)",
                  "Custo Aquisição (€)", "Comissões (€)", "Mais-Valia (€)",
                  "Resultado", "Corretora"]

    ws_mv.append(cabecalhos)
    for i, h in enumerate(cabecalhos, 1):
        estilo_cabecalho(ws_mv.cell(1, i))

    ws_mv.row_dimensions[1].height = 30

    for mv in mais_valias:
        row = [
            mv["data"].strftime("%d/%m/%Y"),
            mv["ticker"],
            mv["quantidade"],
            mv["valor_venda"],
            mv["custo_aquisicao"],
            mv["comissoes"],
            mv["mais_valia"],
            mv["tipo_resultado"],
            mv["corretora"],
        ]
        ws_mv.append(row)
        r = ws_mv.max_row
        cor = COR_GANHO if mv["mais_valia"] >= 0 else COR_PERDA
        for c in range(1, 10):
            ws_mv.cell(r, c).fill = PatternFill("solid", fgColor=cor)
        ws_mv.cell(r, 7).font = Font(bold=True)

    auto_largura(ws_mv)

    # Totais
    if mais_valias:
        ws_mv.append([])
        ws_mv.append(["TOTAL", "", "",
                       round(sum(m["valor_venda"] for m in mais_valias), 2),
                       round(sum(m["custo_aquisicao"] for m in mais_valias), 2),
                       round(sum(m["comissoes"] for m in mais_valias), 2),
                       round(sum(m["mais_valia"] for m in mais_valias), 2)])
        r = ws_mv.max_row
        for c in range(1, 8):
            ws_mv.cell(r, c).font = Font(bold=True)
            ws_mv.cell(r, c).fill = PatternFill("solid", fgColor=COR_NEUTRO)

    # ── Folha 3: Dividendos ──────────────────────────────────
    ws_div = wb.create_sheet("Dividendos")
    cab_div = ["Data", "Ticker", "Valor Bruto (€)", "Retenção (€)", "Líquido (€)", "Corretora", "Moeda"]

    ws_div.append(cab_div)
    for i, h in enumerate(cab_div, 1):
        estilo_cabecalho(ws_div.cell(1, i))
    ws_div.row_dimensions[1].height = 30

    for d in dividendos:
        ws_div.append([
            d["data"].strftime("%d/%m/%Y"),
            d["ticker"],
            d["valor"],
            d["retencao"],
            d["liquido"],
            d["corretora"],
            d["moeda"],
        ])

    auto_largura(ws_div)

    if dividendos:
        ws_div.append([])
        ws_div.append(["TOTAL", "",
                        round(sum(d["valor"] for d in dividendos), 2),
                        round(sum(d["retencao"] for d in dividendos), 2),
                        round(sum(d["liquido"] for d in dividendos), 2)])
        r = ws_div.max_row
        for c in range(1, 6):
            ws_div.cell(r, c).font = Font(bold=True)
            ws_div.cell(r, c).fill = PatternFill("solid", fgColor=COR_NEUTRO)

    wb.save(caminho_saida)
    return caminho_saida


# ──────────────────────────────────────────────────────────────
# Exportar para PDF
# ──────────────────────────────────────────────────────────────

def exportar_pdf(resultado: dict, caminho_saida: str):
    """
    Gera um relatório PDF com resumo fiscal completo.
    """
    try:
        from reportlab.lib.pagesizes import A4
        from reportlab.lib import colors
        from reportlab.lib.units import cm
        from reportlab.platypus import (SimpleDocTemplate, Table, TableStyle,
                                        Paragraph, Spacer)
        from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
        from reportlab.lib.enums import TA_CENTER, TA_LEFT
    except ImportError:
        raise ImportError("Instala reportlab: pip install reportlab")

    resumo      = resultado["resumo"]
    mais_valias = resultado["mais_valias"]
    dividendos  = resultado["dividendos"]

    doc    = SimpleDocTemplate(caminho_saida, pagesize=A4,
                               leftMargin=2*cm, rightMargin=2*cm,
                               topMargin=2*cm, bottomMargin=2*cm)
    styles = getSampleStyleSheet()
    story  = []

    # Estilos personalizados
    titulo_style = ParagraphStyle("titulo", parent=styles["Title"],
                                  fontSize=20, textColor=colors.HexColor("#1a1a2e"),
                                  spaceAfter=6)
    sub_style    = ParagraphStyle("sub", parent=styles["Normal"],
                                  fontSize=10, textColor=colors.grey, spaceAfter=20)
    sec_style    = ParagraphStyle("sec", parent=styles["Heading2"],
                                  fontSize=13, textColor=colors.HexColor("#1a1a2e"),
                                  spaceBefore=16, spaceAfter=8)
    normal       = styles["Normal"]

    # Cabeçalho
    story.append(Paragraph("💰 Cofre Fiscal", titulo_style))
    story.append(Paragraph(
        f"Relatório Fiscal — Ano {resumo['ano']} · "
        f"Gerado em {datetime.now().strftime('%d/%m/%Y %H:%M')}",
        sub_style
    ))

    # Caixa de resumo
    story.append(Paragraph("Resumo Fiscal", sec_style))

    dados_res = [
        ["Indicador", "Valor"],
        ["Número de operações de venda", str(resumo["n_operacoes"])],
        ["Total de ganhos", f"€ {resumo['total_ganhos']:,.2f}"],
        ["Total de perdas", f"€ {resumo['total_perdas']:,.2f}"],
        ["Saldo líquido de mais-valias", f"€ {resumo['saldo_mais_valias']:,.2f}"],
        ["Total de dividendos recebidos", f"€ {resumo['total_dividendos']:,.2f}"],
        ["Retenções na fonte (dividendos)", f"€ {resumo['total_retencoes']:,.2f}"],
        ["Imposto estimado (28% sobre saldo)", f"€ {resumo['imposto_estimado']:,.2f}"],
    ]

    t_res = Table(dados_res, colWidths=[10*cm, 6*cm])
    t_res.setStyle(TableStyle([
        ("BACKGROUND",   (0, 0), (-1, 0), colors.HexColor("#1a1a2e")),
        ("TEXTCOLOR",    (0, 0), (-1, 0), colors.white),
        ("FONTNAME",     (0, 0), (-1, 0), "Helvetica-Bold"),
        ("FONTSIZE",     (0, 0), (-1, 0), 11),
        ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, colors.HexColor("#f5f5f5")]),
        ("FONTNAME",     (0, 1), (-1, -1), "Helvetica"),
        ("FONTSIZE",     (0, 1), (-1, -1), 10),
        ("ALIGN",        (1, 0), (1, -1), "RIGHT"),
        ("GRID",         (0, 0), (-1, -1), 0.5, colors.HexColor("#dddddd")),
        ("TOPPADDING",   (0, 0), (-1, -1), 6),
        ("BOTTOMPADDING",(0, 0), (-1, -1), 6),
        ("LEFTPADDING",  (0, 0), (-1, -1), 8),
    ]))
    story.append(t_res)

    # Tabela de mais-valias
    if mais_valias:
        story.append(Paragraph("Operações de Venda (Mais-Valias)", sec_style))
        cab = ["Data", "Ticker", "Qtd.", "Venda €", "Custo €", "Mais-Valia €", "Result."]
        dados_mv = [cab]
        for mv in mais_valias:
            dados_mv.append([
                mv["data"].strftime("%d/%m/%y"),
                mv["ticker"],
                f"{mv['quantidade']:.0f}",
                f"€{mv['valor_venda']:,.2f}",
                f"€{mv['custo_aquisicao']:,.2f}",
                f"€{mv['mais_valia']:,.2f}",
                mv["tipo_resultado"],
            ])

        t_mv = Table(dados_mv, colWidths=[2.2*cm, 2*cm, 1.5*cm, 3*cm, 3*cm, 3*cm, 2*cm])
        estilos_mv = [
            ("BACKGROUND",   (0, 0), (-1, 0), colors.HexColor("#2d4059")),
            ("TEXTCOLOR",    (0, 0), (-1, 0), colors.white),
            ("FONTNAME",     (0, 0), (-1, 0), "Helvetica-Bold"),
            ("FONTSIZE",     (0, 0), (-1, -1), 8),
            ("GRID",         (0, 0), (-1, -1), 0.3, colors.HexColor("#cccccc")),
            ("TOPPADDING",   (0, 0), (-1, -1), 4),
            ("BOTTOMPADDING",(0, 0), (-1, -1), 4),
            ("LEFTPADDING",  (0, 0), (-1, -1), 4),
        ]
        for i, mv in enumerate(mais_valias, 1):
            cor = colors.HexColor("#d4edda") if mv["mais_valia"] >= 0 else colors.HexColor("#f8d7da")
            estilos_mv.append(("BACKGROUND", (0, i), (-1, i), cor))

        t_mv.setStyle(TableStyle(estilos_mv))
        story.append(t_mv)

    # Tabela de dividendos
    if dividendos:
        story.append(Paragraph("Dividendos Recebidos", sec_style))
        cab_d = ["Data", "Ticker", "Valor Bruto €", "Retenção €", "Líquido €", "Corretora"]
        dados_d = [cab_d]
        for d in dividendos:
            dados_d.append([
                d["data"].strftime("%d/%m/%y"),
                d["ticker"],
                f"€{d['valor']:,.2f}",
                f"€{d['retencao']:,.2f}",
                f"€{d['liquido']:,.2f}",
                d["corretora"],
            ])

        t_div = Table(dados_d, colWidths=[2.5*cm, 2.5*cm, 3.5*cm, 3*cm, 3*cm, 2.5*cm])
        t_div.setStyle(TableStyle([
            ("BACKGROUND",   (0, 0), (-1, 0), colors.HexColor("#155724")),
            ("TEXTCOLOR",    (0, 0), (-1, 0), colors.white),
            ("FONTNAME",     (0, 0), (-1, 0), "Helvetica-Bold"),
            ("FONTSIZE",     (0, 0), (-1, -1), 8),
            ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, colors.HexColor("#f0f9f4")]),
            ("GRID",         (0, 0), (-1, -1), 0.3, colors.HexColor("#cccccc")),
            ("TOPPADDING",   (0, 0), (-1, -1), 4),
            ("BOTTOMPADDING",(0, 0), (-1, -1), 4),
            ("LEFTPADDING",  (0, 0), (-1, -1), 4),
        ]))
        story.append(t_div)

    # Aviso legal
    story.append(Spacer(1, 1*cm))
    story.append(Paragraph(
        "⚠️  Este relatório é meramente informativo. Os valores são estimativas "
        "calculadas com base nos dados importados. Consulta sempre um contabilista "
        "ou a AT para a tua declaração de IRS oficial.",
        ParagraphStyle("aviso", parent=normal, fontSize=8,
                       textColor=colors.grey, borderColor=colors.grey,
                       borderWidth=1, borderPadding=6)
    ))

    doc.build(story)
    return caminho_saida
