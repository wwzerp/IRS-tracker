"""
app.py — Interface gráfica principal do Cofre Fiscal
Construída com CustomTkinter para um aspeto moderno e profissional.
"""

import customtkinter as ctk
from tkinter import filedialog, messagebox
import threading
import os
import sys
from pathlib import Path
from datetime import datetime

# Adicionar o diretório raiz ao path para imports
sys.path.insert(0, str(Path(__file__).parent.parent))

from core.parser import detetar_e_parse
from core.calculadora import calcular_mais_valias, carteira_atual
from exporters.exportador import exportar_excel, exportar_pdf


# ──────────────────────────────────────────────────────────────
# Configuração visual
# ──────────────────────────────────────────────────────────────
ctk.set_appearance_mode("dark")
ctk.set_default_color_theme("blue")

COR_FUNDO      = "#0d0f14"
COR_CARD       = "#13161e"
COR_CARD2      = "#191d28"
COR_AZUL       = "#3b82f6"
COR_VERDE      = "#22c55e"
COR_VERMELHO   = "#ef4444"
COR_AMARELO    = "#f59e0b"
COR_TEXTO      = "#f0f2f8"
COR_TEXTO_2    = "#8a91a8"
COR_BORDA      = "#2a2d3a"


class CofreFiscal(ctk.CTk):
    """Janela principal da aplicação."""

    def __init__(self):
        super().__init__()

        self.title("💰 Cofre Fiscal — Gestão de IRS para Investidores")
        self.geometry("1100x720")
        self.minsize(900, 600)
        self.configure(fg_color=COR_FUNDO)

        # Estado interno
        self.transacoes   = []   # Todas as transações importadas
        self.resultado    = None  # Resultado do último cálculo
        self.ano_fiscal   = ctk.IntVar(value=datetime.now().year - 1)

        self._construir_interface()

    # ──────────────────────────────────────────────────────────
    # Construção da Interface
    # ──────────────────────────────────────────────────────────

    def _construir_interface(self):
        """Constrói toda a interface gráfica."""

        # Grid principal: barra lateral + conteúdo
        self.grid_columnconfigure(1, weight=1)
        self.grid_rowconfigure(0, weight=1)

        self._construir_barra_lateral()
        self._construir_area_principal()

    def _construir_barra_lateral(self):
        """Barra lateral com logo, navegação e ações."""
        sidebar = ctk.CTkFrame(self, fg_color=COR_CARD, width=220, corner_radius=0)
        sidebar.grid(row=0, column=0, sticky="nsew")
        sidebar.grid_propagate(False)
        sidebar.grid_rowconfigure(8, weight=1)

        # Logo
        logo = ctk.CTkLabel(sidebar, text="💰 Cofre Fiscal",
                             font=ctk.CTkFont(size=20, weight="bold"),
                             text_color=COR_TEXTO)
        logo.grid(row=0, column=0, padx=20, pady=(24, 4), sticky="w")

        versao = ctk.CTkLabel(sidebar, text="v1.0 · Portugal",
                               font=ctk.CTkFont(size=11),
                               text_color=COR_TEXTO_2)
        versao.grid(row=1, column=0, padx=20, pady=(0, 20), sticky="w")

        # Separador
        sep = ctk.CTkFrame(sidebar, height=1, fg_color=COR_BORDA)
        sep.grid(row=2, column=0, padx=16, pady=4, sticky="ew")

        # Ano fiscal
        ctk.CTkLabel(sidebar, text="Ano Fiscal",
                     font=ctk.CTkFont(size=12),
                     text_color=COR_TEXTO_2).grid(row=3, column=0, padx=20, pady=(16, 4), sticky="w")

        anos = [str(a) for a in range(datetime.now().year - 1, 2018, -1)]
        self.combo_ano = ctk.CTkComboBox(
            sidebar, values=anos, width=180,
            font=ctk.CTkFont(size=13),
            command=lambda v: self.ano_fiscal.set(int(v))
        )
        self.combo_ano.set(str(datetime.now().year - 1))
        self.combo_ano.grid(row=4, column=0, padx=20, pady=(0, 16), sticky="w")

        # Botão importar
        ctk.CTkButton(
            sidebar, text="📂  Importar CSV",
            font=ctk.CTkFont(size=13, weight="bold"),
            fg_color=COR_AZUL, hover_color="#2563eb",
            height=42, corner_radius=10,
            command=self._importar_csv
        ).grid(row=5, column=0, padx=16, pady=6, sticky="ew")

        # Botão calcular
        ctk.CTkButton(
            sidebar, text="⚙️  Calcular IRS",
            font=ctk.CTkFont(size=13, weight="bold"),
            fg_color="#7c3aed", hover_color="#6d28d9",
            height=42, corner_radius=10,
            command=self._calcular
        ).grid(row=6, column=0, padx=16, pady=6, sticky="ew")

        # Botão exportar
        ctk.CTkButton(
            sidebar, text="📊  Exportar Relatório",
            font=ctk.CTkFont(size=13),
            fg_color=COR_CARD2, hover_color=COR_BORDA,
            border_color=COR_BORDA, border_width=1,
            height=42, corner_radius=10,
            command=self._exportar
        ).grid(row=7, column=0, padx=16, pady=6, sticky="ew")

        # Status na base da sidebar
        self.label_status = ctk.CTkLabel(
            sidebar, text="Nenhum ficheiro importado",
            font=ctk.CTkFont(size=11), text_color=COR_TEXTO_2,
            wraplength=190
        )
        self.label_status.grid(row=9, column=0, padx=16, pady=16, sticky="sw")

    def _construir_area_principal(self):
        """Área principal com tabs: Resumo, Mais-Valias, Dividendos, Carteira."""
        area = ctk.CTkFrame(self, fg_color=COR_FUNDO, corner_radius=0)
        area.grid(row=0, column=1, sticky="nsew", padx=0)
        area.grid_columnconfigure(0, weight=1)
        area.grid_rowconfigure(1, weight=1)

        # Tabs
        self.tabview = ctk.CTkTabview(
            area, fg_color=COR_CARD,
            segmented_button_fg_color=COR_CARD2,
            segmented_button_selected_color=COR_AZUL,
            segmented_button_selected_hover_color="#2563eb",
            segmented_button_unselected_color=COR_CARD2,
            segmented_button_unselected_hover_color=COR_BORDA,
        )
        self.tabview.grid(row=0, column=0, sticky="nsew",
                          padx=20, pady=(20, 10), rowspan=2)
        area.grid_rowconfigure(0, weight=1)

        # Criar tabs
        self.tabview.add("📊 Resumo")
        self.tabview.add("📈 Mais-Valias")
        self.tabview.add("💵 Dividendos")
        self.tabview.add("📁 Carteira")
        self.tabview.add("📋 Transações")

        self._construir_tab_resumo()
        self._construir_tab_mais_valias()
        self._construir_tab_dividendos()
        self._construir_tab_carteira()
        self._construir_tab_transacoes()

    # ──────────────────────────────────────────────────────────
    # Tab: Resumo
    # ──────────────────────────────────────────────────────────

    def _construir_tab_resumo(self):
        tab = self.tabview.tab("📊 Resumo")
        tab.grid_columnconfigure((0, 1, 2, 3), weight=1)

        # Mensagem de boas-vindas (visível antes de importar)
        self.frame_boas_vindas = ctk.CTkFrame(tab, fg_color="transparent")
        self.frame_boas_vindas.grid(row=0, column=0, columnspan=4,
                                     sticky="nsew", pady=60)
        tab.grid_rowconfigure(0, weight=1)

        ctk.CTkLabel(self.frame_boas_vindas, text="💰",
                     font=ctk.CTkFont(size=56)).pack(pady=(0, 12))
        ctk.CTkLabel(self.frame_boas_vindas,
                     text="Bem-vindo ao Cofre Fiscal",
                     font=ctk.CTkFont(size=22, weight="bold"),
                     text_color=COR_TEXTO).pack()
        ctk.CTkLabel(self.frame_boas_vindas,
                     text="Importa o teu CSV do DEGIRO ou Interactive Brokers\n"
                          "e calcula automaticamente as tuas mais-valias para o IRS.",
                     font=ctk.CTkFont(size=13), text_color=COR_TEXTO_2,
                     justify="center").pack(pady=12)

        ctk.CTkButton(
            self.frame_boas_vindas, text="📂  Importar CSV do DEGIRO ou IBKR",
            font=ctk.CTkFont(size=14, weight="bold"),
            fg_color=COR_AZUL, hover_color="#2563eb",
            height=50, corner_radius=12, width=340,
            command=self._importar_csv
        ).pack(pady=8)

        # Cards de métricas (ocultos até calcular)
        self.frame_metricas = ctk.CTkFrame(tab, fg_color="transparent")

        self.cards_metricas = {}
        metricas = [
            ("saldo_mais_valias", "Saldo Mais-Valias", "€ —", "neutral"),
            ("total_dividendos",  "Dividendos",        "€ —", "verde"),
            ("imposto_estimado",  "Imposto Estimado",  "€ —", "vermelho"),
            ("n_operacoes",       "N.º Operações",     "—",   "azul"),
        ]

        self.frame_metricas.grid_columnconfigure((0, 1, 2, 3), weight=1)

        for i, (chave, titulo, valor_inicial, cor) in enumerate(metricas):
            card = self._criar_card_metrica(self.frame_metricas, titulo, valor_inicial, cor)
            card.grid(row=0, column=i, padx=8, pady=8, sticky="ew")
            self.cards_metricas[chave] = card

        # Área de detalhe de resumo
        self.texto_resumo = ctk.CTkTextbox(
            self.frame_metricas, height=320,
            font=ctk.CTkFont(family="Courier New", size=12),
            fg_color=COR_CARD2, text_color=COR_TEXTO,
            border_color=COR_BORDA, border_width=1
        )
        self.texto_resumo.grid(row=1, column=0, columnspan=4,
                                padx=8, pady=8, sticky="nsew")
        self.frame_metricas.grid_rowconfigure(1, weight=1)

        self._atualizar_resumo_inicial()

    def _criar_card_metrica(self, parent, titulo, valor, cor="azul"):
        """Cria um card de métrica reutilizável."""
        cores = {
            "azul":    (COR_AZUL,     "#1e3a5f"),
            "verde":   (COR_VERDE,    "#14532d"),
            "vermelho":(COR_VERMELHO, "#7f1d1d"),
            "neutral": (COR_TEXTO_2,  COR_CARD2),
        }
        cor_txt, cor_bg = cores.get(cor, cores["azul"])

        frame = ctk.CTkFrame(parent, fg_color=cor_bg,
                              corner_radius=12, border_color=COR_BORDA, border_width=1)

        ctk.CTkLabel(frame, text=titulo,
                     font=ctk.CTkFont(size=11), text_color=COR_TEXTO_2).pack(padx=16, pady=(14, 2))
        lbl = ctk.CTkLabel(frame, text=valor,
                            font=ctk.CTkFont(size=22, weight="bold"),
                            text_color=cor_txt)
        lbl.pack(padx=16, pady=(0, 14))

        frame._valor_label = lbl
        return frame

    def _atualizar_resumo_inicial(self):
        """Atualiza o texto de resumo com os dados calculados."""
        self.texto_resumo.configure(state="normal")
        self.texto_resumo.delete("1.0", "end")
        self.texto_resumo.insert("end",
            "  Importa um ficheiro CSV para ver o teu resumo fiscal aqui.\n\n"
            "  Como exportar do DEGIRO:\n"
            "    1. Acede a conta.degiro.pt\n"
            "    2. Menu lateral → Conta → Exportar\n"
            "    3. Seleciona 'Movimentos de conta' e o período desejado\n"
            "    4. Exporta em formato CSV\n\n"
            "  Como exportar do Interactive Brokers:\n"
            "    1. Acede ao Client Portal ou TWS\n"
            "    2. Relatórios → Extratos de conta\n"
            "    3. Seleciona 'Atividade' e o período anual\n"
            "    4. Formato: CSV\n"
        )
        self.texto_resumo.configure(state="disabled")

    # ──────────────────────────────────────────────────────────
    # Tabs de dados (Mais-Valias, Dividendos, Carteira, Transações)
    # ──────────────────────────────────────────────────────────

    def _construir_tab_mais_valias(self):
        tab = self.tabview.tab("📈 Mais-Valias")
        tab.grid_columnconfigure(0, weight=1)
        tab.grid_rowconfigure(0, weight=1)
        self.lista_mais_valias = self._criar_lista_scrollable(tab)
        self.lista_mais_valias.grid(row=0, column=0, sticky="nsew")

    def _construir_tab_dividendos(self):
        tab = self.tabview.tab("💵 Dividendos")
        tab.grid_columnconfigure(0, weight=1)
        tab.grid_rowconfigure(0, weight=1)
        self.lista_dividendos = self._criar_lista_scrollable(tab)
        self.lista_dividendos.grid(row=0, column=0, sticky="nsew")

    def _construir_tab_carteira(self):
        tab = self.tabview.tab("📁 Carteira")
        tab.grid_columnconfigure(0, weight=1)
        tab.grid_rowconfigure(0, weight=1)
        self.lista_carteira = self._criar_lista_scrollable(tab)
        self.lista_carteira.grid(row=0, column=0, sticky="nsew")

    def _construir_tab_transacoes(self):
        tab = self.tabview.tab("📋 Transações")
        tab.grid_columnconfigure(0, weight=1)
        tab.grid_rowconfigure(0, weight=1)
        self.lista_transacoes = self._criar_lista_scrollable(tab)
        self.lista_transacoes.grid(row=0, column=0, sticky="nsew")

    def _criar_lista_scrollable(self, parent):
        """Cria um frame scrollable para listas de dados."""
        frame = ctk.CTkScrollableFrame(
            parent, fg_color="transparent",
            scrollbar_button_color=COR_BORDA,
        )
        return frame

    # ──────────────────────────────────────────────────────────
    # Ações principais
    # ──────────────────────────────────────────────────────────

    def _importar_csv(self):
        """Abre diálogo para selecionar um ou mais CSVs."""
        caminhos = filedialog.askopenfilenames(
            title="Selecionar ficheiros CSV",
            filetypes=[("Ficheiros CSV", "*.csv"), ("Todos os ficheiros", "*.*")]
        )
        if not caminhos:
            return

        self.label_status.configure(text="⏳ A importar...")
        threading.Thread(target=self._importar_em_background,
                         args=(caminhos,), daemon=True).start()

    def _importar_em_background(self, caminhos):
        """Importa os CSVs numa thread separada para não bloquear a UI."""
        novas = []
        erros = []

        for caminho in caminhos:
            try:
                transacoes, corretora = detetar_e_parse(caminho)
                novas.extend(transacoes)
                print(f"✅ {Path(caminho).name}: {len(transacoes)} transações ({corretora})")
            except Exception as e:
                erros.append(f"{Path(caminho).name}: {e}")

        self.transacoes.extend(novas)

        # Atualizar UI na thread principal
        self.after(0, lambda: self._pos_importacao(novas, erros, caminhos))

    def _pos_importacao(self, novas, erros, caminhos):
        """Chamado após importação: atualiza estado e UI."""
        n_ficheiros = len(caminhos)
        n_transacoes = len(novas)

        if erros:
            messagebox.showwarning(
                "Atenção",
                f"Importação concluída com erros:\n\n" + "\n".join(erros)
            )

        self.label_status.configure(
            text=f"✅ {len(self.transacoes)} transações\n"
                 f"de {n_ficheiros} ficheiro(s)"
        )

        # Mostrar transações importadas
        self._preencher_transacoes()

        # Esconder boas-vindas, mostrar carteira parcial
        self.frame_boas_vindas.grid_remove()
        self.frame_metricas.grid(row=0, column=0, columnspan=4,
                                  sticky="nsew", padx=8, pady=8)
        self.tabview.tab("📊 Resumo").grid_rowconfigure(0, weight=1)

        # Preencher carteira atual
        self._preencher_carteira()

        messagebox.showinfo(
            "Importação concluída",
            f"✅ {n_transacoes} transações importadas de {n_ficheiros} ficheiro(s).\n\n"
            f"Clica em '⚙️ Calcular IRS' para apurar as mais-valias."
        )

    def _calcular(self):
        """Calcula mais-valias e dividendos para o ano selecionado."""
        if not self.transacoes:
            messagebox.showwarning("Sem dados",
                "Importa primeiro um ficheiro CSV do DEGIRO ou IBKR.")
            return

        ano = int(self.combo_ano.get())
        self.label_status.configure(text="⏳ A calcular...")

        threading.Thread(
            target=self._calcular_em_background,
            args=(ano,), daemon=True
        ).start()

    def _calcular_em_background(self, ano):
        try:
            resultado = calcular_mais_valias(self.transacoes, ano)
            self.resultado = resultado
            self.after(0, lambda: self._pos_calculo(resultado, ano))
        except Exception as e:
            self.after(0, lambda: messagebox.showerror("Erro no cálculo", str(e)))

    def _pos_calculo(self, resultado, ano):
        """Atualiza toda a UI com os resultados do cálculo."""
        resumo = resultado["resumo"]

        # Atualizar cards
        saldo = resumo["saldo_mais_valias"]
        self.cards_metricas["saldo_mais_valias"]._valor_label.configure(
            text=f"€ {saldo:,.2f}",
            text_color=COR_VERDE if saldo >= 0 else COR_VERMELHO
        )
        self.cards_metricas["total_dividendos"]._valor_label.configure(
            text=f"€ {resumo['total_dividendos']:,.2f}"
        )
        self.cards_metricas["imposto_estimado"]._valor_label.configure(
            text=f"€ {resumo['imposto_estimado']:,.2f}"
        )
        self.cards_metricas["n_operacoes"]._valor_label.configure(
            text=str(resumo["n_operacoes"])
        )

        # Texto de resumo detalhado
        self.texto_resumo.configure(state="normal")
        self.texto_resumo.delete("1.0", "end")
        self.texto_resumo.insert("end", self._formatar_resumo(resumo, ano))
        self.texto_resumo.configure(state="disabled")

        # Preencher listas
        self._preencher_mais_valias(resultado["mais_valias"])
        self._preencher_dividendos(resultado["dividendos"])

        self.label_status.configure(
            text=f"✅ Calculado\nAno {ano} · {resumo['n_operacoes']} ops."
        )

        messagebox.showinfo(
            "Cálculo concluído",
            f"✅ Mais-valias apuradas para {ano}!\n\n"
            f"Saldo: € {saldo:,.2f}\n"
            f"Imposto estimado (28%): € {resumo['imposto_estimado']:,.2f}\n\n"
            f"Usa 'Exportar Relatório' para gerar o Excel ou PDF."
        )

    def _exportar(self):
        """Exporta o relatório para Excel e/ou PDF."""
        if not self.resultado:
            messagebox.showwarning("Sem resultados",
                "Calcula primeiro as mais-valias antes de exportar.")
            return

        pasta = filedialog.askdirectory(title="Escolhe a pasta para guardar o relatório")
        if not pasta:
            return

        ano   = int(self.combo_ano.get())
        base  = os.path.join(pasta, f"cofre_fiscal_{ano}")
        erros = []

        try:
            exportar_excel(self.resultado, base + ".xlsx")
        except Exception as e:
            erros.append(f"Excel: {e}")

        try:
            exportar_pdf(self.resultado, base + ".pdf")
        except Exception as e:
            erros.append(f"PDF: {e}")

        if erros:
            messagebox.showwarning("Exportação parcial",
                "Alguns formatos falharam:\n" + "\n".join(erros))
        else:
            messagebox.showinfo("Exportação concluída",
                f"✅ Relatório guardado em:\n{pasta}\n\n"
                f"• cofre_fiscal_{ano}.xlsx\n"
                f"• cofre_fiscal_{ano}.pdf")

    # ──────────────────────────────────────────────────────────
    # Preencher listas de dados
    # ──────────────────────────────────────────────────────────

    def _preencher_mais_valias(self, mais_valias):
        """Preenche a tab de mais-valias com os dados calculados."""
        for widget in self.lista_mais_valias.winfo_children():
            widget.destroy()

        if not mais_valias:
            ctk.CTkLabel(self.lista_mais_valias,
                         text="Sem operações de venda neste ano.",
                         text_color=COR_TEXTO_2).pack(pady=40)
            return

        # Cabeçalho
        self._linha_cabecalho(self.lista_mais_valias,
                               ["Data", "Ticker", "Quantidade",
                                "Valor Venda", "Custo Aquis.", "Mais-Valia", "Resultado"])

        for mv in sorted(mais_valias, key=lambda x: x["data"], reverse=True):
            cor = COR_VERDE if mv["mais_valia"] >= 0 else COR_VERMELHO
            self._linha_dados(self.lista_mais_valias, [
                mv["data"].strftime("%d/%m/%Y"),
                mv["ticker"],
                f"{mv['quantidade']:.0f}",
                f"€ {mv['valor_venda']:,.2f}",
                f"€ {mv['custo_aquisicao']:,.2f}",
                f"€ {mv['mais_valia']:,.2f}",
                mv["tipo_resultado"],
            ], cor_destaque=cor, coluna_destaque=5)

    def _preencher_dividendos(self, dividendos):
        for widget in self.lista_dividendos.winfo_children():
            widget.destroy()

        if not dividendos:
            ctk.CTkLabel(self.lista_dividendos,
                         text="Sem dividendos neste ano.",
                         text_color=COR_TEXTO_2).pack(pady=40)
            return

        self._linha_cabecalho(self.lista_dividendos,
                               ["Data", "Ticker", "Valor Bruto", "Retenção", "Líquido", "Corretora"])

        for d in sorted(dividendos, key=lambda x: x["data"], reverse=True):
            self._linha_dados(self.lista_dividendos, [
                d["data"].strftime("%d/%m/%Y"),
                d["ticker"],
                f"€ {d['valor']:,.2f}",
                f"€ {d['retencao']:,.2f}",
                f"€ {d['liquido']:,.2f}",
                d["corretora"],
            ], cor_destaque=COR_VERDE, coluna_destaque=4)

    def _preencher_carteira(self):
        for widget in self.lista_carteira.winfo_children():
            widget.destroy()

        posicoes = carteira_atual(self.transacoes)

        if not posicoes:
            ctk.CTkLabel(self.lista_carteira,
                         text="Nenhuma posição aberta.",
                         text_color=COR_TEXTO_2).pack(pady=40)
            return

        self._linha_cabecalho(self.lista_carteira,
                               ["Ticker", "Quantidade", "Preço Médio", "Custo Total"])

        for p in posicoes:
            self._linha_dados(self.lista_carteira, [
                p["ticker"],
                f"{p['quantidade']:.4f}",
                f"€ {p['preco_medio']:,.4f}",
                f"€ {p['custo_total']:,.2f}",
            ])

    def _preencher_transacoes(self):
        for widget in self.lista_transacoes.winfo_children():
            widget.destroy()

        if not self.transacoes:
            ctk.CTkLabel(self.lista_transacoes,
                         text="Nenhuma transação importada.",
                         text_color=COR_TEXTO_2).pack(pady=40)
            return

        self._linha_cabecalho(self.lista_transacoes,
                               ["Data", "Ticker", "Tipo", "Quantidade", "Preço", "Total", "Corretora"])

        for t in sorted(self.transacoes, key=lambda x: x["data"], reverse=True):
            cor = COR_VERDE if t["tipo"] == "COMPRA" else (
                  COR_VERMELHO if t["tipo"] == "VENDA" else COR_AMARELO)
            self._linha_dados(self.lista_transacoes, [
                t["data"].strftime("%d/%m/%Y"),
                t["ticker"],
                t["tipo"],
                f"{t['quantidade']:.4f}",
                f"€ {t['preco']:,.4f}",
                f"€ {t['total']:,.2f}",
                t["corretora"],
            ], cor_destaque=cor, coluna_destaque=2)

    # ──────────────────────────────────────────────────────────
    # Componentes de UI reutilizáveis
    # ──────────────────────────────────────────────────────────

    def _linha_cabecalho(self, parent, colunas):
        """Cria uma linha de cabeçalho para uma tabela."""
        frame = ctk.CTkFrame(parent, fg_color=COR_CARD2,
                              corner_radius=8, height=36)
        frame.pack(fill="x", padx=4, pady=(4, 2))
        frame.pack_propagate(False)

        for col in colunas:
            ctk.CTkLabel(frame, text=col,
                         font=ctk.CTkFont(size=11, weight="bold"),
                         text_color=COR_TEXTO_2).pack(side="left", padx=10, expand=True)

    def _linha_dados(self, parent, valores, cor_destaque=None, coluna_destaque=None):
        """Cria uma linha de dados para uma tabela."""
        frame = ctk.CTkFrame(parent, fg_color=COR_CARD,
                              corner_radius=6, height=34)
        frame.pack(fill="x", padx=4, pady=1)
        frame.pack_propagate(False)

        for i, val in enumerate(valores):
            cor = cor_destaque if i == coluna_destaque else COR_TEXTO
            peso = "bold" if i == coluna_destaque else "normal"
            ctk.CTkLabel(frame, text=str(val),
                         font=ctk.CTkFont(size=12, weight=peso),
                         text_color=cor).pack(side="left", padx=10, expand=True)

    def _formatar_resumo(self, resumo, ano) -> str:
        """Formata o texto de resumo fiscal detalhado."""
        saldo = resumo["saldo_mais_valias"]
        sinal = "+" if saldo >= 0 else ""

        return (
            f"  ╔══════════════════════════════════════════════════════╗\n"
            f"  ║          RESUMO FISCAL — ANO {ano}                     ║\n"
            f"  ╚══════════════════════════════════════════════════════╝\n\n"
            f"  📊 MAIS-VALIAS\n"
            f"  ─────────────────────────────────────────\n"
            f"  Operações de venda:        {resumo['n_operacoes']:>10}\n"
            f"  Total de ganhos:           € {resumo['total_ganhos']:>12,.2f}\n"
            f"  Total de perdas:           € {resumo['total_perdas']:>12,.2f}\n"
            f"  Saldo líquido:             € {sinal}{saldo:>11,.2f}\n\n"
            f"  💵 DIVIDENDOS\n"
            f"  ─────────────────────────────────────────\n"
            f"  Dividendos brutos:         € {resumo['total_dividendos']:>12,.2f}\n"
            f"  Retenções na fonte:        € {resumo['total_retencoes']:>12,.2f}\n\n"
            f"  🏛️  IRS ESTIMADO\n"
            f"  ─────────────────────────────────────────\n"
            f"  Taxa (tributação autónoma):          {resumo['taxa_irs']}%\n"
            f"  Base tributável:           € {max(0, saldo):>12,.2f}\n"
            f"  Imposto estimado:          € {resumo['imposto_estimado']:>12,.2f}\n\n"
            f"  ⚠️  Nota: Este valor é uma estimativa. Consulta sempre\n"
            f"      um contabilista para a tua declaração oficial.\n"
        )


# ──────────────────────────────────────────────────────────────
# Ponto de entrada
# ──────────────────────────────────────────────────────────────

def main():
    app = CofreFiscal()
    app.mainloop()


if __name__ == "__main__":
    main()
