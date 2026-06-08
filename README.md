# 💰 Cofre Fiscal

App desktop para calcular mais-valias e apurar IRS de investimentos em Portugal.
Suporta DEGIRO e Interactive Brokers.

## Instalação

```bash
# 1. Clonar o repositório
git clone https://github.com/teu-utilizador/cofre-fiscal.git
cd cofre-fiscal

# 2. Instalar dependências
pip install -r requirements.txt

# 3. Lançar a aplicação
python main.py
```

## Como usar

1. **Exportar CSV** da tua corretora:
   - **DEGIRO**: conta.degiro.pt → Conta → Exportar → Movimentos de conta → CSV
   - **IBKR**: Client Portal → Relatórios → Extratos → Atividade → CSV

2. **Importar** o CSV na app (botão "📂 Importar CSV")

3. **Selecionar o ano fiscal** no menu lateral

4. **Calcular** (botão "⚙️ Calcular IRS")

5. **Exportar** relatório em Excel e PDF

## Estrutura

```
cofre-fiscal/
├── main.py                  # Ponto de entrada
├── requirements.txt
├── core/
│   ├── parser.py            # Leitura de CSVs (DEGIRO + IBKR)
│   └── calculadora.py       # Cálculo FIFO de mais-valias
├── ui/
│   └── app.py               # Interface gráfica (CustomTkinter)
└── exporters/
    └── exportador.py        # Exportação Excel e PDF
```

## Funcionalidades

- ✅ Importação automática de CSV do DEGIRO e Interactive Brokers
- ✅ Cálculo de mais-valias pelo método FIFO (exigido pela AT)
- ✅ Apuramento de dividendos e retenções na fonte
- ✅ Estimativa de IRS (taxa de 28% — tributação autónoma)
- ✅ Carteira atual com preço médio por ativo
- ✅ Exportação para Excel (3 folhas) e PDF
- ✅ Interface moderna com tema escuro

## Aviso Legal

Este programa é meramente informativo. Consulta sempre um contabilista
ou a AT para a tua declaração de IRS oficial.
