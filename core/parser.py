"""
parser.py — Leitura e normalização de extratos do DEGIRO e Interactive Brokers
Converte os formatos diferentes de cada corretora para um formato interno unificado.
"""

import pandas as pd
from datetime import datetime
from pathlib import Path


# ──────────────────────────────────────────────────────────────
# Formato interno unificado de uma transação:
# {
#   "data":       datetime,
#   "ticker":     str,       ex: "AAPL"
#   "nome":       str,       ex: "Apple Inc."
#   "tipo":       str,       "COMPRA" | "VENDA" | "DIVIDENDO"
#   "quantidade": float,
#   "preco":      float,     preço por unidade em EUR
#   "total":      float,     valor total da operação em EUR
#   "comissao":   float,
#   "corretora":  str,       "DEGIRO" | "IBKR"
#   "moeda":      str,       "EUR" | "USD" | ...
#   "retencao":   float,     retenção na fonte (dividendos)
# }
# ──────────────────────────────────────────────────────────────


def parse_degiro(caminho_csv: str) -> list:
    """
    Lê um CSV exportado do DEGIRO (Conta > Exportar > Movimentos).
    """
    try:
        df = pd.read_csv(caminho_csv, sep=",", encoding="utf-8-sig")
    except Exception:
        df = pd.read_csv(caminho_csv, sep=";", encoding="utf-8-sig")

    df.columns = df.columns.str.strip().str.lower()
    transacoes = []

    for _, row in df.iterrows():
        try:
            data_str = str(row.get("data", row.get("date", ""))).strip()
            if not data_str or data_str == "nan":
                continue

            data = _parse_data(data_str)
            if not data:
                continue

            produto    = str(row.get("produto", row.get("product", ""))).strip()
            quantidade = _to_float(row.get("quantidade", row.get("quantity", 0)))
            preco      = _to_float(row.get("preco", row.get("price", 0)))
            valor      = _to_float(row.get("valor", row.get("value", 0)))
            comissao   = abs(_to_float(row.get("comissoes", row.get("fees", 0))))
            moeda      = str(row.get("moeda local", row.get("currency", "EUR"))).strip()

            if quantidade == 0:
                continue

            tipo = "COMPRA" if quantidade > 0 else "VENDA"

            transacoes.append({
                "data":       data,
                "ticker":     _extrair_ticker(produto),
                "nome":       produto,
                "tipo":       tipo,
                "quantidade": abs(quantidade),
                "preco":      abs(preco),
                "total":      abs(valor),
                "comissao":   comissao,
                "corretora":  "DEGIRO",
                "moeda":      moeda,
                "retencao":   0.0,
            })

        except Exception as e:
            print(f"[DEGIRO] Linha ignorada: {e}")
            continue

    return transacoes


def parse_ibkr(caminho_csv: str) -> list:
    """
    Lê um CSV exportado do Interactive Brokers.
    O IBKR exporta ficheiros com múltiplas secções — encontramos
    as secções 'Trades' e 'Dividends' e processamos cada uma.
    """
    transacoes = []

    with open(caminho_csv, "r", encoding="utf-8-sig") as f:
        linhas = f.readlines()

    trades     = _extrair_seccao_ibkr(linhas, "Trades")
    dividendos = _extrair_seccao_ibkr(linhas, "Dividends")

    # Processar trades
    for row in trades:
        try:
            if row.get("DataDiscriminator", "") != "Order":
                continue

            data_str  = str(row.get("Date/Time", "")).strip()
            data      = _parse_data(data_str.split(",")[0].strip())
            if not data:
                continue

            ticker    = str(row.get("Symbol", "")).strip()
            quantidade = _to_float(row.get("Quantity", 0))
            preco     = _to_float(row.get("T. Price", row.get("Price", 0)))
            total     = _to_float(row.get("Proceeds", 0))
            comissao  = abs(_to_float(row.get("Comm/Fee", row.get("Comm in EUR", 0))))
            moeda     = str(row.get("Currency", "EUR")).strip()

            if quantidade == 0:
                continue

            tipo = "COMPRA" if quantidade > 0 else "VENDA"

            transacoes.append({
                "data":       data,
                "ticker":     ticker,
                "nome":       ticker,
                "tipo":       tipo,
                "quantidade": abs(quantidade),
                "preco":      abs(preco),
                "total":      abs(total),
                "comissao":   comissao,
                "corretora":  "IBKR",
                "moeda":      moeda,
                "retencao":   0.0,
            })

        except Exception as e:
            print(f"[IBKR Trades] Linha ignorada: {e}")
            continue

    # Processar dividendos
    for row in dividendos:
        try:
            data_str  = str(row.get("Date", "")).strip()
            data      = _parse_data(data_str)
            if not data:
                continue

            descricao = str(row.get("Description", "")).strip()
            valor     = _to_float(row.get("Amount", 0))
            moeda     = str(row.get("Currency", "EUR")).strip()

            if valor <= 0:
                continue

            ticker = descricao.split("(")[0].strip() if "(" in descricao else descricao.split()[0]

            transacoes.append({
                "data":       data,
                "ticker":     ticker,
                "nome":       descricao,
                "tipo":       "DIVIDENDO",
                "quantidade": 0.0,
                "preco":      0.0,
                "total":      valor,
                "comissao":   0.0,
                "corretora":  "IBKR",
                "moeda":      moeda,
                "retencao":   0.0,
            })

        except Exception as e:
            print(f"[IBKR Dividendos] Linha ignorada: {e}")
            continue

    return transacoes


def detetar_e_parse(caminho_csv: str) -> tuple:
    """
    Deteta automaticamente se o CSV é do DEGIRO ou IBKR
    e chama o parser correto.
    Retorna (transacoes, nome_corretora).
    """
    caminho = Path(caminho_csv)
    if not caminho.exists():
        raise FileNotFoundError(f"Ficheiro não encontrado: {caminho_csv}")

    with open(caminho_csv, "r", encoding="utf-8-sig", errors="ignore") as f:
        primeiras_linhas = f.read(500).lower()

    if "degiro" in primeiras_linhas or "produto" in primeiras_linhas:
        return parse_degiro(caminho_csv), "DEGIRO"
    elif "interactive brokers" in primeiras_linhas or "trades" in primeiras_linhas:
        return parse_ibkr(caminho_csv), "IBKR"
    else:
        try:
            resultado = parse_degiro(caminho_csv)
            if resultado:
                return resultado, "DEGIRO"
        except Exception:
            pass
        return parse_ibkr(caminho_csv), "IBKR"


# ──────────────────────────────────────────────────────────────
# Funções auxiliares internas
# ──────────────────────────────────────────────────────────────

def _parse_data(texto: str):
    """Tenta converter texto em datetime com vários formatos."""
    formatos = [
        "%d-%m-%Y", "%Y-%m-%d", "%d/%m/%Y",
        "%m/%d/%Y", "%d %b %Y", "%Y%m%d",
        "%d-%m-%Y %H:%M", "%Y-%m-%d %H:%M:%S",
    ]
    texto = str(texto).strip()
    for fmt in formatos:
        try:
            return datetime.strptime(texto[:len(fmt)], fmt)
        except ValueError:
            continue
    return None


def _to_float(valor) -> float:
    """Converte texto (com vírgulas, parênteses, símbolos) para float."""
    if isinstance(valor, (int, float)):
        return float(valor)
    texto = str(valor).strip()
    if not texto or texto in ("nan", "-", ""):
        return 0.0
    texto = texto.replace("€", "").replace("$", "").replace(" ", "")
    if texto.startswith("(") and texto.endswith(")"):
        texto = "-" + texto[1:-1]
    if "," in texto and "." in texto:
        if texto.index(",") > texto.index("."):
            texto = texto.replace(".", "").replace(",", ".")
        else:
            texto = texto.replace(",", "")
    elif "," in texto:
        texto = texto.replace(",", ".")
    try:
        return float(texto)
    except ValueError:
        return 0.0


def _extrair_ticker(nome_produto: str) -> str:
    """Tenta extrair o ticker do nome do produto."""
    nome = str(nome_produto).strip().upper()
    partes = nome.split()
    if partes and len(partes[0]) <= 5:
        return partes[0]
    return nome[:10]


def _extrair_seccao_ibkr(linhas: list, nome_seccao: str) -> list:
    """Extrai uma secção específica do CSV multi-secção do IBKR."""
    rows = []
    header = None
    dentro = False

    for linha in linhas:
        partes = [p.strip().strip('"') for p in linha.split(",")]
        if not partes:
            continue

        if partes[0] == nome_seccao:
            if len(partes) > 1 and partes[1] == "Header":
                header = partes[2:]
                dentro = True
            elif dentro and len(partes) > 1 and partes[1] == "Data" and header:
                row = dict(zip(header, partes[2:]))
                rows.append(row)
            elif dentro and len(partes) > 1 and partes[1] == "Total":
                dentro = False

    return rows
