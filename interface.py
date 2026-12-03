"""Janela principal (tkinter)."""
import csv
import tkinter as tk
from datetime import datetime
from tkinter import filedialog, messagebox, ttk

import serial

import comunicacao
import simulacao

COR_CLASSE = {"Pequeno": "#2e7d32", "Medio": "#ef6c00", "Grande": "#c62828", "Sem objeto": "#757575"}
INTERVALO_SERIAL_MS = 100
INTERVALO_SIM_MS = 500
MAX_HISTORICO = 5000


class App:
    def __init__(self, root):
        self.root = root
        root.title("Classificador de objetos - Interface")
        root.minsize(950, 620)
        self.leitor = comunicacao.LeitorSerial()
        self.modo = tk.StringVar(value="simulado")
        self.auto_sim = tk.BooleanVar(value=False)
        self.ignoradas = 0
        self._montar_topo()
        self._montar_indicadores()
        self._montar_historico()
        self._set_status("Pronto. Modo simulado.", "gray")
        self.atualizar_portas()
        self._loop_serial()
        self._loop_sim()
        root.protocol("WM_DELETE_WINDOW", self.sair)

    # ---------- Montagem da janela ----------
    def _montar_topo(self):
        f = ttk.LabelFrame(self.root, text="Conexao e modo de operacao")
        f.pack(fill="x", padx=8, pady=6)

        ttk.Radiobutton(f, text="Simulado", variable=self.modo, value="simulado",
                        command=self._troca_modo).grid(row=0, column=0, padx=6, pady=4)
        ttk.Radiobutton(f, text="Serial", variable=self.modo, value="serial",
                        command=self._troca_modo).grid(row=0, column=1, padx=6)

        self.cb_porta = ttk.Combobox(f, width=12, state="readonly")
        self.cb_porta.grid(row=0, column=2, padx=4)
        ttk.Button(f, text="Atualizar", command=self.atualizar_portas).grid(row=0, column=3, padx=2)
        self.bt_conectar = ttk.Button(f, text="Conectar", command=self.conectar)
        self.bt_conectar.grid(row=0, column=4, padx=2)
        self.bt_desconectar = ttk.Button(f, text="Desconectar", command=self.desconectar, state="disabled")
        self.bt_desconectar.grid(row=0, column=5, padx=2)
        self.lb_conexao = tk.Label(f, text="Desconectado", fg="gray", width=16)
        self.lb_conexao.grid(row=0, column=6, padx=6)

        self.cb_obj = ttk.Combobox(f, width=12, state="readonly", values=list(simulacao.OBJETOS))
        self.cb_obj.current(0)
        self.cb_obj.grid(row=1, column=2, padx=4, pady=4)
        self.bt_sim = ttk.Button(f, text="Enviar leitura", command=self.enviar_simulada)
        self.bt_sim.grid(row=1, column=3, columnspan=2, padx=2, sticky="we")
        self.ck_auto = ttk.Checkbutton(f, text="Automatico (500 ms)", variable=self.auto_sim)
        self.ck_auto.grid(row=1, column=5, columnspan=2, sticky="w")
        ttk.Label(f, text="Modo simulado:").grid(row=1, column=0, columnspan=2, sticky="e")
        self._troca_modo()

    

    def _montar_indicadores(self):
        f = ttk.LabelFrame(self.root, text="Leitura atual")
        f.pack(fill="x", padx=8, pady=6)

        for c in range(3):
            f.columnconfigure(c, weight=1)

        self.v_dist1 = self._indicador(f, "Sensor 1 (cm)", 0, 0)
        self.v_dist2 = self._indicador(f, "Sensor 2 (cm)", 0, 1)
        self.v_comp = self._indicador(f, "Comprimento (cm)", 0, 2)

        self.v_ir = self._indicador(f, "IR (ADC 0-4095)", 1, 0)
        self.v_estado_ir = self._indicador(f, "IR Digital", 1, 1)

        self.lb_classe = tk.Label(
            f,
            text="---",
            font=("Segoe UI", 32, "bold"),
            fg="white",
            bg="#757575",
            pady=8
        )

        self.lb_classe.grid(
            row=2, column=0, columnspan=3,
            sticky="we", padx=6, pady=6
        )

        self.lb_status = tk.Label(f, anchor="w")

        self.lb_status.grid(
            row=3, column=0, columnspan=3,
            sticky="we", padx=6
        )

    def _indicador(self, pai, titulo, r, c):
        fr = ttk.Frame(pai)
        fr.grid(row=r, column=c, padx=6, pady=4)
        ttk.Label(fr, text=titulo).pack()
        v = tk.StringVar(value="--")
        tk.Label(fr, textvariable=v, font=("Segoe UI", 22, "bold")).pack()
        return v

    def _montar_historico(self):
        f = ttk.LabelFrame(self.root, text="Historico")
        f.pack(fill="both", expand=True, padx=8, pady=6)
        cols = (
        "hora", "dist1", "dist2", "comp",
        "classe", "adc", "estado_ir"
        )

        titulos = (
            "Horario", "S1 (cm)", "S2 (cm)",
            "Comprimento (cm)", "Classe", "ADC", "IR Digital"
        )
        self.tabela = ttk.Treeview(f, columns=cols, show="headings", height=8)
        for c, t in zip(cols, titulos):
            self.tabela.heading(c, text=t)
            self.tabela.column(c, width=120, anchor="center")
        sb = ttk.Scrollbar(f, orient="vertical", command=self.tabela.yview)
        self.tabela.configure(yscrollcommand=sb.set)
        self.tabela.grid(row=0, column=0, columnspan=3, sticky="nsew")
        sb.grid(row=0, column=3, sticky="ns")
        f.rowconfigure(0, weight=1)
        f.columnconfigure(0, weight=1)
        ttk.Button(f, text="Limpar", command=self.limpar).grid(row=1, column=1, padx=4, pady=4)
        ttk.Button(f, text="Exportar CSV", command=self.exportar).grid(row=1, column=2, padx=4, pady=4)

    # ---------- Funcao unica de atualizacao (simulado e serial) ----------
    def atualizar_leitura(self, d1, d2, comp, classe, adc, estado_ir):
        dist1 = f"{d1:.2f}" if d1 >= 0 else "---"
        dist2 = f"{d2:.2f}" if d2 >= 0 else "---"

        self.v_dist1.set(dist1)
        self.v_dist2.set(dist2)
        self.v_comp.set(f"{comp:.2f}")
        self.v_ir.set(str(adc))
        self.v_estado_ir.set(estado_ir)

        self.lb_classe.config(
            text=classe,
            bg=COR_CLASSE.get(classe, "#757575")
        )
        hora = datetime.now().strftime("%H:%M:%S")
        self.tabela.insert(
            "", 0,
            values=(
                hora,
                dist1,
                dist2,
                f"{comp:.2f}",
                classe,
                adc,
                estado_ir
            )
        )
        filhos = self.tabela.get_children()

        if len(filhos) > MAX_HISTORICO:
            self.tabela.delete(filhos[-1])

    def _set_status(self, texto, cor="black"):
        self.lb_status.config(text=texto, fg=cor)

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
        self.cb_porta.config(state="readonly" if serial_ else "disabled")
        self.bt_conectar.config(state="normal" if serial_ and not self.leitor.aberta else "disabled")
        self.bt_sim.config(state="disabled" if serial_ else "normal")
        self.cb_obj.config(state="disabled" if serial_ else "readonly")
        self.ck_auto.config(state="disabled" if serial_ else "normal")

    def atualizar_portas(self):
        portas = comunicacao.listar_portas()
        self.cb_porta["values"] = portas
        if portas:
            self.cb_porta.current(0)
        else:
            self.cb_porta.set("")
            self._set_status("Nenhuma porta serial encontrada.", "#ef6c00")

    def conectar(self):
        porta = self.cb_porta.get()
        if not porta:
            self._set_status("Selecione uma porta COM.", "#c62828")
            return
        try:
            self.leitor.abrir(porta)
        except serial.SerialException as e:
            self._set_status(f"Falha ao abrir {porta}: {e} (feche o Monitor Serial da Arduino IDE)", "#c62828")
            return
        self.ignoradas = 0
        self.lb_conexao.config(text=f"Conectado {porta}", fg="#2e7d32")
        self.bt_conectar.config(state="disabled")
        self.bt_desconectar.config(state="normal")
        self._set_status("Conectado. Aguardando dados do ESP32...", "gray")

    def desconectar(self, silencioso=False):
        self.leitor.fechar()
        self.lb_conexao.config(text="Desconectado", fg="gray")
        self.bt_desconectar.config(state="disabled")
        if self.modo.get() == "serial":
            self.bt_conectar.config(state="normal")
        if not silencioso:
            self._set_status("Desconectado.", "gray")

    def _loop_serial(self):
        if self.leitor.aberta:
            try:
                for linha in self.leitor.ler_linhas():
                    self._processar_linha(linha)
            except serial.SerialException as e:
                self.desconectar(silencioso=True)
                self._set_status(f"Conexao perdida: {e}", "#c62828")
            except OSError as e:  # alguns drivers levantam OSError ao remover o cabo
                self.desconectar(silencioso=True)
                self._set_status(f"Conexao perdida: {e}", "#c62828")
        self.root.after(INTERVALO_SERIAL_MS, self._loop_serial)

    def _processar_linha(self, linha):
        try:
            leitura = comunicacao.interpretar(linha)
        except ValueError as e:
            self.ignoradas += 1
            self._set_status(f"Linha ignorada ({self.ignoradas}): {e}", "#ef6c00")
            return
        if leitura is None:
            self._set_status("Sem eco: leitura invalida (nao registrada).", "#ef6c00")
            return
        self._set_status("Recebendo dados.", "#2e7d32")
        self.atualizar_leitura(*leitura)

    # ---------- Historico ----------
    def limpar(self):
        self.tabela.delete(*self.tabela.get_children())

    def exportar(self):
        linhas = [self.tabela.item(i)["values"] for i in reversed(self.tabela.get_children())]
        if not linhas:
            messagebox.showinfo("Exportar", "O historico esta vazio.")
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
                w.writerow([
                    "horario",
                    "distancia_s1_cm",
                    "distancia_s2_cm",
                    "comprimento_cm",
                    "classe",
                    "adc",
                    "estado_ir"
                ])
                w.writerows(linhas)
            self._set_status(f"Exportado: {caminho}", "#2e7d32")
        except OSError as e:
            messagebox.showerror("Exportar", f"Nao foi possivel salvar: {e}")

    def sair(self):
        self.leitor.fechar()
        self.root.destroy()
