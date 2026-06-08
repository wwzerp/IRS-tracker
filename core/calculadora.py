"""
calculadora.py — Cálculo de mais-valias pelo método FIFO
e apuramento de dividendos.

O método FIFO (First In, First Out) é o exigido pela AT portuguesa:
quando vendemos ações, considera-se que vendemos primeiro as que
compramos há mais tempo.
"""

from datetime import datetime
from collections import defaultdict


def calcular_mais_valias(transacoes: list, ano: int) -> dict:
    """
    Calcula todas as mais-valias e dividendos para um determinado ano fiscal.

    Parâmetros:
        transacoes: lista de dicts no formato interno unificado
        ano: ano fiscal (ex: 2023)

    Retorna um dict com:
        {
            "mais_valias":   list de dicts com cada realização
            "dividendos":    list de dicts com cada dividendo
            "resumo":        dict com totais
        }
    """
    # Ordenar por data (essencial para o FIFO funcionar corretamente)
    todas = sorted(transacoes, key=lambda x: x["data"])

    # Carteira: fila FIFO de lotes por ticker
    # carteira[ticker] = [ {"data": ..., "quantidade": ..., "preco": ..., "comissao": ...}, ... ]
    carteira = defaultdict(list)

    mais_valias = []
    dividendos  = []

    for t in todas:
        ticker    = t["ticker"]
        tipo      = t["tipo"]
        data_op   = t["data"]
        quantidade = t["quantidade"]
        preco     = t["preco"]
        total     = t["total"]
        comissao  = t["comissao"]
        corretora = t["corretora"]

        if tipo == "COMPRA":
            # Adicionar lote à carteira (FIFO — adiciona ao fim da fila)
            carteira[ticker].append({
                "data":       data_op,
                "quantidade": quantidade,
                "preco":      preco if preco > 0 else (total / quantidade if quantidade else 0),
                "comissao":   comissao,
            })

        elif tipo == "VENDA":
            # Calcular custo de aquisição pelo método FIFO
            quantidade_a_vender = quantidade
            custo_total         = 0.0
            comissoes_compra    = 0.0
            lotes_usados        = []

            fila = carteira[ticker]
            while quantidade_a_vender > 0 and fila:
                lote = fila[0]

                if lote["quantidade"] <= quantidade_a_vender:
                    # Usar o lote todo
                    usado = lote["quantidade"]
                    custo_total      += usado * lote["preco"]
                    comissoes_compra += lote["comissao"] * (usado / lote["quantidade"])
                    lotes_usados.append({
                        "data_compra": lote["data"],
                        "quantidade":  usado,
                        "preco":       lote["preco"],
                    })
                    quantidade_a_vender -= usado
                    fila.pop(0)
                else:
                    # Usar só parte do lote
                    usado = quantidade_a_vender
                    fracao = usado / lote["quantidade"]
                    custo_total      += usado * lote["preco"]
                    comissoes_compra += lote["comissao"] * fracao
                    lotes_usados.append({
                        "data_compra": lote["data"],
                        "quantidade":  usado,
                        "preco":       lote["preco"],
                    })
                    lote["quantidade"]  -= usado
                    lote["comissao"]    -= lote["comissao"] * fracao
                    quantidade_a_vender = 0

            # Calcular mais-valia
            valor_venda      = total if total > 0 else quantidade * preco
            custo_aquisicao  = custo_total + comissoes_compra + comissao
            mais_valia       = valor_venda - custo_aquisicao
            mais_valia_bruta = valor_venda - custo_total

            # Só registar realizações do ano pedido
            if data_op.year == ano:
                mais_valias.append({
                    "data":            data_op,
                    "ticker":          ticker,
                    "quantidade":      quantidade,
                    "valor_venda":     round(valor_venda, 2),
                    "custo_aquisicao": round(custo_total, 2),
                    "comissoes":       round(comissoes_compra + comissao, 2),
                    "mais_valia":      round(mais_valia, 2),
                    "mais_valia_bruta": round(mais_valia_bruta, 2),
                    "corretora":       corretora,
                    "lotes":           lotes_usados,
                    "tipo_resultado":  "GANHO" if mais_valia >= 0 else "PERDA",
                })

        elif tipo == "DIVIDENDO":
            if data_op.year == ano:
                retencao = t.get("retencao", 0.0)
                dividendos.append({
                    "data":      data_op,
                    "ticker":    ticker,
                    "nome":      t.get("nome", ticker),
                    "valor":     round(total, 2),
                    "retencao":  round(retencao, 2),
                    "liquido":   round(total - retencao, 2),
                    "corretora": corretora,
                    "moeda":     t.get("moeda", "EUR"),
                })

    # Calcular resumo
    total_ganhos  = sum(mv["mais_valia"] for mv in mais_valias if mv["mais_valia"] > 0)
    total_perdas  = sum(mv["mais_valia"] for mv in mais_valias if mv["mais_valia"] < 0)
    saldo_liquido = total_ganhos + total_perdas
    total_divid   = sum(d["valor"] for d in dividendos)
    total_retenc  = sum(d["retencao"] for d in dividendos)

    # IRS: taxa de 28% sobre mais-valias (tributação autónoma)
    imposto_estimado = max(0, saldo_liquido * 0.28)

    resumo = {
        "ano":                ano,
        "n_operacoes":        len(mais_valias),
        "total_ganhos":       round(total_ganhos, 2),
        "total_perdas":       round(total_perdas, 2),
        "saldo_mais_valias":  round(saldo_liquido, 2),
        "total_dividendos":   round(total_divid, 2),
        "total_retencoes":    round(total_retenc, 2),
        "imposto_estimado":   round(imposto_estimado, 2),
        "taxa_irs":           28.0,
    }

    return {
        "mais_valias": mais_valias,
        "dividendos":  dividendos,
        "resumo":      resumo,
    }


def carteira_atual(transacoes: list) -> list:
    """
    Calcula a carteira de posições abertas atualmente (sem data de corte).
    Útil para mostrar o que o utilizador tem em carteira.

    Retorna lista de dicts:
        { "ticker", "quantidade", "preco_medio", "custo_total" }
    """
    carteira = defaultdict(list)

    for t in sorted(transacoes, key=lambda x: x["data"]):
        ticker     = t["ticker"]
        tipo       = t["tipo"]
        quantidade = t["quantidade"]
        preco      = t["preco"] if t["preco"] > 0 else (t["total"] / quantidade if quantidade else 0)
        comissao   = t["comissao"]

        if tipo == "COMPRA":
            carteira[ticker].append({
                "quantidade": quantidade,
                "preco":      preco,
                "comissao":   comissao,
            })

        elif tipo == "VENDA":
            qtd_a_vender = quantidade
            fila = carteira[ticker]
            while qtd_a_vender > 0 and fila:
                lote = fila[0]
                if lote["quantidade"] <= qtd_a_vender:
                    qtd_a_vender -= lote["quantidade"]
                    fila.pop(0)
                else:
                    lote["quantidade"] -= qtd_a_vender
                    qtd_a_vender = 0

    resultado = []
    for ticker, lotes in carteira.items():
        lotes_validos = [l for l in lotes if l["quantidade"] > 0]
        if not lotes_validos:
            continue

        qtd_total   = sum(l["quantidade"] for l in lotes_validos)
        custo_total = sum(l["quantidade"] * l["preco"] + l["comissao"] for l in lotes_validos)
        preco_medio = custo_total / qtd_total if qtd_total else 0

        resultado.append({
            "ticker":      ticker,
            "quantidade":  round(qtd_total, 6),
            "preco_medio": round(preco_medio, 4),
            "custo_total": round(custo_total, 2),
        })

    return sorted(resultado, key=lambda x: x["custo_total"], reverse=True)
