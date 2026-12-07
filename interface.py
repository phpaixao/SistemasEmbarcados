"""Janela principal (tkinter) - visual minimalista.

A versao anterior esta em interface_classica.py (python main.py --classica).
"""
import csv
import tkinter as tk
from collections import deque
from datetime import datetime
from tkinter import filedialog, messagebox, ttk

import serial

import comunicacao
import simulacao

# ---------- Paleta ----------
FUNDO = "#ffffff"
TEXTO = "#1c1c1e"
SUAVE = "#8e8e93"
LINHA = "#e5e5ea"
CONTROLE = "#f2f2f7"
COR_CLASSE = {"Pequeno": "#34a853", "Medio": "#f29900", "Grande": "#d93025", "Sem objeto": "#aeaeb2"}
COR_STATUS = {"ok": "#34a853", "aviso": "#f29900", "erro": "#d93025", "info": "#0a84ff", "neutro": SUAVE}
LIMIARES = (1.0, 5.0, 10.0)  # fronteiras entre classes (cm)

FONTE = "Segoe UI"

INTERVALO_SERIAL_MS = 100
INTERVALO_SIM_MS = 500
MAX_HISTORICO = 5000
PONTOS_GRAFICO = 120


def misturar(cor1, cor2, t):
    """Interpola duas cores hex (t=0 -> cor1, t=1 -> cor2)."""
    a = [int(cor1[i:i + 2], 16) for i in (1, 3, 5)]
    b = [int(cor2[i:i + 2], 16) for i in (1, 3, 5)]
    return "#" + "".join(f"{round(x + (y - x) * t):02x}" for x, y in zip(a, b))


class App:
    def __init__(self, root):
        self.root = root
        root.title("Classificador de objetos")
        root.configure(bg=FUNDO)
        root.minsize(860, 760)
        self.leitor = comunicacao.LeitorSerial()
        self.modo = tk.StringVar(value="simulado")
        self.auto_sim = tk.BooleanVar(value=False)
        self.ignoradas = 0
        self.serie = deque(maxlen=PONTOS_GRAFICO)
        self.ultima_classe = None
        self.ultima = None
        self._status = ""
        self._estilo()
        self._montar_topo()
        self._montar_rodape()
        self._montar_leitura()
        self._montar_historico()
        self._troca_modo()
        self._set_status("Pronto.", "neutro")
        self.atualizar_portas()
        self._loop_serial()
        self._loop_sim()
        root.protocol("WM_DELETE_WINDOW", self.sair)

    # ---------- Estilo e componentes ----------
    def _estilo(self):
        st = ttk.Style(self.root)
        st.theme_use("clam")
        st.configure("Min.TCombobox", fieldbackground=CONTROLE, background=CONTROLE, foreground=TEXTO,
                     arrowcolor=SUAVE, bordercolor=CONTROLE, lightcolor=CONTROLE, darkcolor=CONTROLE,
                     selectbackground=CONTROLE, selectforeground=TEXTO, padding=(8, 4))
        st.map("Min.TCombobox", fieldbackground=[("readonly", CONTROLE)], foreground=[("disabled", SUAVE)])
        self.root.option_add("*TCombobox*Listbox.background", FUNDO)
        self.root.option_add("*TCombobox*Listbox.foreground", TEXTO)
        self.root.option_add("*TCombobox*Listbox.selectBackground", CONTROLE)
        self.root.option_add("*TCombobox*Listbox.selectForeground", TEXTO)
        self.root.option_add("*TCombobox*Listbox.font", (FONTE, 10))
        st.configure("Min.Treeview", background=FUNDO, fieldbackground=FUNDO, foreground=TEXTO,
                     bordercolor=FUNDO, lightcolor=FUNDO, darkcolor=FUNDO, rowheight=28, font=(FONTE, 10))
        st.map("Min.Treeview", background=[("selected", CONTROLE)], foreground=[("selected", TEXTO)])
        st.configure("Min.Treeview.Heading", background=FUNDO, foreground=SUAVE, relief="flat",
                     bordercolor=LINHA, lightcolor=FUNDO, darkcolor=FUNDO, font=(FONTE, 9))
        st.map("Min.Treeview.Heading", background=[("active", FUNDO)])
        st.layout("Min.Treeview", [("Treeview.treearea", {"sticky": "nswe"})])  # sem moldura
        st.configure("Min.Vertical.TScrollbar", troughcolor=FUNDO, background=LINHA, bordercolor=FUNDO,
                     arrowcolor=SUAVE, lightcolor=LINHA, darkcolor=LINHA, gripcount=0, arrowsize=10)

    def _botao(self, pai, texto, comando):
        return tk.Button(pai, text=texto, command=comando, font=(FONTE, 9), bg=CONTROLE, fg=TEXTO,
                         activebackground=LINHA, activeforeground=TEXTO, disabledforeground="#c7c7cc",
                         relief="flat", bd=0, padx=12, pady=4, cursor="hand2")

    def _texto(self, pai, texto="", tamanho=9, cor=SUAVE, peso="normal"):
        return tk.Label(pai, text=texto, bg=FUNDO, fg=cor, font=(FONTE, tamanho, peso))

    # ---------- Montagem da janela ----------
    def _montar_topo(self):
        f = tk.Frame(self.root, bg=FUNDO)
        f.pack(fill="x", padx=32, pady=(24, 0))
        self._texto(f, "Classificador de objetos", 13, TEXTO, "bold").pack(side="left")
        self.lb_conexao = self._texto(f)
        self.lb_conexao.pack(side="right")

        f = tk.Frame(self.root, bg=FUNDO)
        f.pack(fill="x", padx=32, pady=(14, 0))
        self.radios = {}
        for texto, valor in (("Simulado", "simulado"), ("Serial", "serial")):
            rb = tk.Radiobutton(f, text=texto, value=valor, variable=self.modo, command=self._troca_modo,
                                indicatoron=0, font=(FONTE, 9), bg=CONTROLE, fg=TEXTO, selectcolor=TEXTO,
                                activebackground=LINHA, activeforeground=TEXTO, relief="flat", bd=0,
                                padx=14, pady=4, cursor="hand2")
            rb.pack(side="left")
            self.radios[valor] = rb

        # controles do modo serial
        self.fr_serial = tk.Frame(f, bg=FUNDO)
        self.cb_porta = ttk.Combobox(self.fr_serial, width=8, state="readonly", style="Min.TCombobox",
                                     font=(FONTE, 9))
        self.cb_porta.pack(side="left")
        self._botao(self.fr_serial, "↻", self.atualizar_portas).pack(side="left", padx=(4, 0))
        self.bt_conectar = self._botao(self.fr_serial, "Conectar", self.conectar)
        self.bt_conectar.pack(side="left", padx=(4, 0))
        self.bt_desconectar = self._botao(self.fr_serial, "Desconectar", self.desconectar)
        self.bt_desconectar.config(state="disabled")
        self.bt_desconectar.pack(side="left", padx=(4, 0))

        # controles do modo simulado
        self.fr_sim = tk.Frame(f, bg=FUNDO)
        self.cb_obj = ttk.Combobox(self.fr_sim, width=11, state="readonly", values=list(simulacao.OBJETOS),
                                   style="Min.TCombobox", font=(FONTE, 9))
        self.cb_obj.current(0)
        self.cb_obj.pack(side="left")
        self.bt_sim = self._botao(self.fr_sim, "Enviar", self.enviar_simulada)
        self.bt_sim.pack(side="left", padx=(4, 0))
        self.ck_auto = tk.Checkbutton(self.fr_sim, text="Automático", variable=self.auto_sim, font=(FONTE, 9),
                                      bg=FUNDO, fg=TEXTO, activebackground=FUNDO, selectcolor=FUNDO, bd=0,
                                      cursor="hand2")
        self.ck_auto.pack(side="left", padx=(10, 0))

        tk.Frame(self.root, bg=LINHA, height=1).pack(fill="x", padx=32, pady=(18, 0))

    def _montar_leitura(self):
        topo = tk.Frame(self.root, bg=FUNDO)
        topo.pack(fill="x", padx=32, pady=(22, 0))
        # vista lateral a direita, leitura em destaque a esquerda
        self.cv_lateral = tk.Canvas(topo, bg=FUNDO, highlightthickness=0, width=320, height=250)
        self.cv_lateral.pack(side="right", anchor="n")
        self.cv_lateral.bind("<Configure>", lambda e: self._desenhar_lateral())
        f = tk.Frame(topo, bg=FUNDO)
        f.pack(side="left", anchor="n", fill="x", expand=True)
        self.lb_classe = self._texto(f, "—", 40, TEXTO, "bold")
        self.lb_classe.pack(anchor="w")
        linha = tk.Frame(f, bg=FUNDO)
        linha.pack(anchor="w", pady=(0, 0))
        self.v_comp = tk.StringVar(value="—")
        tk.Label(linha, textvariable=self.v_comp, bg=FUNDO, fg=TEXTO,
                 font=(FONTE + " Light", 26)).pack(side="left")
        self._texto(linha, "cm de comprimento", 11).pack(side="left", anchor="s", padx=(8, 0), pady=(0, 7))
        self.v_sensores = tk.StringVar(value="S1 —    S2 —")
        tk.Label(f, textvariable=self.v_sensores, bg=FUNDO, fg=SUAVE, font=(FONTE, 10)).pack(anchor="w", pady=(4, 0))

        self.cv_grafico = tk.Canvas(self.root, bg=FUNDO, highlightthickness=0, height=100)
        self.cv_grafico.pack(fill="x", padx=32, pady=(12, 0))
        self.cv_grafico.bind("<Configure>", lambda e: self._desenhar_grafico())

    def _montar_historico(self):
        f = tk.Frame(self.root, bg=FUNDO)
        f.pack(fill="both", expand=True, padx=32, pady=(20, 8))
        topo = tk.Frame(f, bg=FUNDO)
        topo.pack(fill="x", pady=(0, 6))
        self._texto(topo, "Histórico", 10, TEXTO, "bold").pack(side="left")
        self._botao(topo, "Exportar CSV", self.exportar).pack(side="right")
        self._botao(topo, "Limpar", self.limpar).pack(side="right", padx=(0, 4))

        corpo = tk.Frame(f, bg=FUNDO)
        corpo.pack(fill="both", expand=True)
        cols = ("hora", "dist1", "dist2", "comp", "classe")
        titulos = ("Horário", "S1 (cm)", "S2 (cm)", "Comprimento (cm)", "Classe")
        self.tabela = ttk.Treeview(corpo, columns=cols, show="headings", style="Min.Treeview")
        for c, t in zip(cols, titulos):
            self.tabela.heading(c, text=t, anchor="w")
            self.tabela.column(c, width=110, anchor="w")
        self.tabela.tag_configure("Sem objeto", foreground=SUAVE)  # leituras vazias em tom apagado
        sb = ttk.Scrollbar(corpo, orient="vertical", command=self.tabela.yview, style="Min.Vertical.TScrollbar")
        self.tabela.configure(yscrollcommand=sb.set)
        self.tabela.pack(side="left", fill="both", expand=True)
        sb.pack(side="right", fill="y")

    def _montar_rodape(self):
        f = tk.Frame(self.root, bg=FUNDO)
        f.pack(side="bottom", fill="x", padx=32, pady=(0, 14))
        self.lb_status = self._texto(f)
        self.lb_status.pack(side="left")
        self.lb_contagem = self._texto(f)
        self.lb_contagem.pack(side="right")

    # ---------- Grafico ----------
    def _desenhar_grafico(self):
        cv = self.cv_grafico
        cv.delete("all")
        w, h = cv.winfo_width(), cv.winfo_height()
        if w < 60 or h < 40:
            return
        dir_, topo, base = 26, 6, 6
        dados = list(self.serie)
        ymax = max([12.0] + [v * 1.1 for v in dados])

        def y(v):
            return topo + (h - topo - base) * (1 - v / ymax)

        cv.create_line(0, y(0), w - dir_, y(0), fill=LINHA)
        for lim in LIMIARES:
            cv.create_line(0, y(lim), w - dir_, y(lim), fill=LINHA, dash=(2, 4))
            cv.create_text(w - dir_ + 6, y(lim), text=f"{lim:g}", fill="#c7c7cc", font=(FONTE, 8), anchor="w")
        if not dados:
            return
        dx = (w - dir_) / (PONTOS_GRAFICO - 1)
        x0 = (w - dir_) - dx * (len(dados) - 1)
        if len(dados) >= 2:
            pts = []
            for i, v in enumerate(dados):
                pts += [x0 + i * dx, y(v)]
            cv.create_line(*pts, fill=TEXTO, width=1.5, smooth=False)
        cor = COR_CLASSE.get(self.ultima_classe, TEXTO)
        xu, yu = w - dir_, y(dados[-1])
        cv.create_oval(xu - 4, yu - 4, xu + 4, yu + 4, fill=cor, outline=FUNDO, width=2)

    def _desenhar_lateral(self):
        """Vista lateral: sensores no alto, feixes ate o alvo, fundo e objeto."""
        cv = self.cv_lateral
        cv.delete("all")
        w, h = cv.winfo_width(), cv.winfo_height()
        if w < 120 or h < 120:
            return
        esq, topo, base = 30, 34, 24
        d1, d2, comp, classe = self.ultima if self.ultima else (-1.0, -1.0, 0.0, None)
        validas = [d for d in (d1, d2) if d >= 0]
        # fundo estimado: menor distancia + comprimento calculado pelo ESP32
        fundo = min(validas) + comp if validas else None
        escala = max([45.0] + [d + 4 for d in validas] + ([fundo + 4] if fundo is not None else []))

        def y(cm):
            return topo + (h - topo - base) * cm / escala

        for cm in range(0, int(escala) + 1, 10):  # regua discreta
            cv.create_line(esq - 4, y(cm), esq, y(cm), fill="#c7c7cc")
            cv.create_text(esq - 8, y(cm), text=str(cm), fill="#c7c7cc", font=(FONTE, 8), anchor="e")
        cv.create_line(esq, y(0), esq, h - base, fill=LINHA)

        area = w - esq
        xs = (esq + area * 0.32, esq + area * 0.70)

        if fundo is not None:
            yf = y(fundo)
            cv.create_line(esq, yf, w, yf, fill=SUAVE)
            cv.create_text(w, yf + 10, text=f"fundo {fundo:.1f} cm".replace(".", ","), fill=SUAVE,
                           font=(FONTE, 8), anchor="e")
            if comp > 0:
                cor = COR_CLASSE.get(classe, TEXTO)
                yo = y(fundo - comp)
                cv.create_rectangle(xs[0] - 30, yo, xs[1] + 30, yf, fill=misturar(FUNDO, cor, 0.14),
                                    outline=cor, width=1.5)
                if yf - yo > 18:
                    cv.create_text((xs[0] + xs[1]) / 2, (yo + yf) / 2, text=f"{comp:.1f} cm".replace(".", ","),
                                   fill=cor, font=(FONTE, 10, "bold"))

        for nome, x, d in (("S1", xs[0], d1), ("S2", xs[1], d2)):
            cv.create_rectangle(x - 18, topo - 24, x + 18, topo - 4, fill=TEXTO, outline="")
            cv.create_text(x, topo - 14, text=nome, fill=FUNDO, font=(FONTE, 8, "bold"))
            if self.ultima is None:
                continue
            if d >= 0:
                cv.create_line(x, topo - 4, x, y(d), fill="#c7c7cc", dash=(2, 3))
                cv.create_line(x - 10, y(d), x + 10, y(d), fill=TEXTO, width=2)
                cv.create_text(x + 14, y(d) - 8, text=f"{d:.1f}".replace(".", ","), fill=SUAVE,
                               font=(FONTE, 8), anchor="w")
            else:
                cv.create_text(x, topo + 12, text="sem eco", fill=COR_STATUS["erro"], font=(FONTE, 8))

    # ---------- Funcao unica de atualizacao (simulado e serial) ----------
    def atualizar_leitura(self, d1, d2, comp, classe):
        dist1 = f"{d1:.2f}" if d1 >= 0 else "---"
        dist2 = f"{d2:.2f}" if d2 >= 0 else "---"
        s1 = f"{d1:.1f} cm" if d1 >= 0 else "sem eco"
        s2 = f"{d2:.1f} cm" if d2 >= 0 else "sem eco"
        self.lb_classe.config(text=classe, fg=COR_CLASSE.get(classe, TEXTO))
        self.v_comp.set(f"{comp:.2f}".replace(".", ","))
        self.v_sensores.set(f"S1 {s1}    S2 {s2}".replace(".", ","))
        self.ultima_classe = classe
        self.ultima = (d1, d2, comp, classe)
        self.serie.append(comp)
        hora = datetime.now().strftime("%H:%M:%S")
        self.tabela.insert("", 0, values=(hora, dist1, dist2, f"{comp:.2f}", classe), tags=(classe,))
        filhos = self.tabela.get_children()
        if len(filhos) > MAX_HISTORICO:
            self.tabela.delete(filhos[-1])
        self._atualizar_contagem()
        self._desenhar_grafico()
        self._desenhar_lateral()

    def _atualizar_contagem(self):
        n = len(self.tabela.get_children())
        texto = f"{n} leitura{'s' if n != 1 else ''}"
        if self.ignoradas:
            texto += f" · {self.ignoradas} ignorada{'s' if self.ignoradas != 1 else ''}"
        self.lb_contagem.config(text=texto)

    def _set_status(self, texto, tipo="neutro"):
        self._status = texto
        self.lb_status.config(text=texto, fg=COR_STATUS[tipo])

    def _set_conexao(self, texto, tipo):
        self.lb_conexao.config(text=f"●  {texto}", fg=COR_STATUS[tipo])

    # ---------- Modo simulado ----------
    def enviar_simulada(self):
        self.atualizar_leitura(*simulacao.gerar(self.cb_obj.get(), ruido=self.auto_sim.get()))

    def _loop_sim(self):
        if self.modo.get() == "simulado" and self.auto_sim.get():
            self.enviar_simulada()
        self.root.after(INTERVALO_SIM_MS, self._loop_sim)

    # ---------- Serial ----------
    def _troca_modo(self):
        serial_ = self.modo.get() == "serial"
        if not serial_:
            self.desconectar(silencioso=True)
        for valor, rb in self.radios.items():
            rb.config(fg=FUNDO if self.modo.get() == valor else TEXTO)
        # mostra so os controles do modo ativo
        (self.fr_sim if serial_ else self.fr_serial).pack_forget()
        (self.fr_serial if serial_ else self.fr_sim).pack(side="left", padx=(16, 0))
        self.bt_conectar.config(state="normal" if serial_ and not self.leitor.aberta else "disabled")
        if not serial_:
            self._set_conexao("Simulação", "neutro")
        elif not self.leitor.aberta:
            self._set_conexao("Desconectado", "neutro")

    def atualizar_portas(self):
        portas = comunicacao.listar_portas()
        self.cb_porta["values"] = portas
        if portas:
            self.cb_porta.current(0)
        else:
            self.cb_porta.set("")
            self._set_status("Nenhuma porta serial encontrada.", "aviso")

    def conectar(self):
        porta = self.cb_porta.get()
        if not porta:
            self._set_status("Selecione uma porta.", "erro")
            return
        try:
            self.leitor.abrir(porta)
        except serial.SerialException as e:
            self._set_status(f"Falha ao abrir {porta}: {e} (feche o Monitor Serial da Arduino IDE)", "erro")
            return
        self.ignoradas = 0
        self._set_conexao(f"Conectado · {porta}", "ok")
        self.bt_conectar.config(state="disabled")
        self.bt_desconectar.config(state="normal")
        self._set_status("Aguardando dados...", "neutro")

    def desconectar(self, silencioso=False):
        self.leitor.fechar()
        self._set_conexao("Desconectado", "neutro")
        self.bt_desconectar.config(state="disabled")
        if self.modo.get() == "serial":
            self.bt_conectar.config(state="normal")
        if not silencioso:
            self._set_status("Desconectado.", "neutro")

    def _loop_serial(self):
        if self.leitor.aberta:
            try:
                for linha in self.leitor.ler_linhas():
                    self._processar_linha(linha)
            except (serial.SerialException, OSError) as e:  # OSError: alguns drivers ao remover o cabo
                self.desconectar(silencioso=True)
                self._set_conexao("Conexão perdida", "erro")
                self._set_status(f"Conexão perdida: {e}", "erro")
        self.root.after(INTERVALO_SERIAL_MS, self._loop_serial)

    def _processar_linha(self, linha):
        if linha.startswith("Tara"):  # mensagem do botao de calibracao
            self._set_status(linha, "erro" if "falhou" in linha else "info")
            return
        if linha.startswith("Sistema de classificacao"):  # mensagem de inicializacao
            return
        try:
            leitura = comunicacao.interpretar(linha)
        except ValueError as e:
            self.ignoradas += 1
            self._atualizar_contagem()
            self._set_status(f"Linha ignorada: {e}", "aviso")
            return
        if leitura is None:
            self._set_status("Sem eco nos dois sensores (leitura não registrada).", "aviso")
            return
        if not self._status.startswith("Tara"):  # mantem o aviso da tara visivel
            self._set_status("Recebendo dados.", "neutro")
        self.atualizar_leitura(*leitura)

    # ---------- Historico ----------
    def limpar(self):
        self.tabela.delete(*self.tabela.get_children())
        self.serie.clear()
        self._atualizar_contagem()
        self._desenhar_grafico()

    def exportar(self):
        linhas = [self.tabela.item(i)["values"] for i in reversed(self.tabela.get_children())]
        if not linhas:
            messagebox.showinfo("Exportar", "O histórico está vazio.")
            return
        nome = f"medicoes_{datetime.now():%Y%m%d_%H%M%S}.csv"
        caminho = filedialog.asksaveasfilename(defaultextension=".csv", initialfile=nome,
                                               filetypes=[("CSV", "*.csv")])
        if not caminho:
            return
        try:
            # ';' e BOM para abrir direto no Excel em portugues
            with open(caminho, "w", newline="", encoding="utf-8-sig") as f:
                w = csv.writer(f, delimiter=";")
                w.writerow(["horario", "distancia_s1_cm", "distancia_s2_cm", "comprimento_cm", "classe"])
                w.writerows(linhas)
            self._set_status(f"Exportado: {caminho}", "ok")
        except OSError as e:
            messagebox.showerror("Exportar", f"Não foi possível salvar: {e}")

    def sair(self):
        self.leitor.fechar()
        self.root.destroy()
