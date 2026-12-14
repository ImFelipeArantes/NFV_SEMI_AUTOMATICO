import threading
import traceback
from pathlib import Path
import customtkinter as ctk
from tkinter import filedialog, messagebox
from PIL import Image

from arquivos.tratamento_teia import TratamentoTeia
from arquivos.tratamento_gaia import (
    trata_nuvens,
    trata_restricao,
    trata_resultado,
    trata_resumosoe,
)
from arquivos.utils_nfv import (
    primeira_analise,
    proximo_acesso,
    acesso_anterior,
    precificar_sevs,
    rodar_backbone,
    fechar_sevs,
)

ctk.set_appearance_mode("System")
ctk.set_default_color_theme("blue")


class AppNFV(ctk.CTk):
    def __init__(self):
        super().__init__()

        self.title("Automação NFV - Tratamento e Fechamento")
        self.geometry("850x620")
        self.minsize(800, 580)

        self.caminho_teia = ""
        self.caminho_04 = Path(__file__).parent / "04_PADRAO.xlsx"

        self.dfs_gaia = {
            "resumosoe": None,
            "nuvens": None,
            "resultado": None,
            "restricao": None,
        }

        self.var_remove_sev = ctk.StringVar(value="N")
        self.var_has_restricao = ctk.StringVar(value="N")

        self._construir_interface()

    def _construir_interface(self):
        self.grid_columnconfigure(0, weight=1)
        self.grid_rowconfigure(4, weight=1)

        # ================= CABEÇALHO =================
        frame_header = ctk.CTkFrame(self, fg_color="transparent")
        frame_header.grid(row=0, column=0, padx=20, pady=(15, 10), sticky="ew")

        try:
            img_logo = ctk.CTkImage(
                dark_image=Image.open("claro.png"),
                light_image=Image.open("claro.png"),
                size=(50, 50),
            )
            lbl_logo = ctk.CTkLabel(frame_header, text="", image=img_logo)
            lbl_logo.pack(side="left", padx=(0, 15))
        except Exception:
            pass

        lbl_titulo = ctk.CTkLabel(
            frame_header,
            text="Sistema de Automação NFV",
            font=ctk.CTkFont(size=22, weight="bold"),
        )
        lbl_titulo.pack(side="left")

        # ================= ETAPA 1: ENTRADA TEIA =================
        frame_etapa1 = ctk.CTkFrame(self)
        frame_etapa1.grid(row=1, column=0, padx=20, pady=8, sticky="ew")
        frame_etapa1.grid_columnconfigure(1, weight=1)

        ctk.CTkLabel(
            frame_etapa1,
            text="1. Base de Entrada (TEIA ou 04_PADRAO)",
            font=ctk.CTkFont(size=14, weight="bold"),
        ).grid(row=0, column=0, columnspan=3, padx=15, pady=(10, 5), sticky="w")

        self.chk_remover = ctk.CTkCheckBox(
            frame_etapa1,
            text="Remover SEVs fora do escopo",
            variable=self.var_remove_sev,
            onvalue="S",
            offvalue="N",
        )
        self.chk_remover.grid(row=1, column=0, padx=15, pady=10, sticky="w")

        self.btn_teia = ctk.CTkButton(
            frame_etapa1,
            text="Importar CSV TEIA",
            command=self.selecionar_e_tratar_teia,
        )
        self.btn_teia.grid(row=1, column=1, padx=10, pady=10, sticky="e")

        self.btn_padrao = ctk.CTkButton(
            frame_etapa1,
            text="Carregar 04_PADRAO Existente",
            fg_color="#4B5563",
            hover_color="#374151",
            command=self.selecionar_arquivo_padrao,
        )
        self.btn_padrao.grid(row=1, column=2, padx=(0, 15), pady=10, sticky="e")

        # ================= ETAPA 2: ARQUIVOS GAIA =================
        frame_etapa2 = ctk.CTkFrame(self)
        frame_etapa2.grid(row=2, column=0, padx=20, pady=8, sticky="ew")
        frame_etapa2.grid_columnconfigure((0, 1, 2, 3), weight=1)

        ctk.CTkLabel(
            frame_etapa2,
            text="2. Arquivos de Retorno do GAIA",
            font=ctk.CTkFont(size=14, weight="bold"),
        ).grid(row=0, column=0, columnspan=4, padx=15, pady=(10, 5), sticky="w")

        self.chk_restricao = ctk.CTkCheckBox(
            frame_etapa2,
            text="Possui arquivo de restrição?",
            variable=self.var_has_restricao,
            onvalue="S",
            offvalue="N",
            command=self.alternar_botao_restricao,
        )
        self.chk_restricao.grid(row=1, column=0, columnspan=4, padx=15, pady=(0, 10), sticky="w")

        self.btn_resumosoe = ctk.CTkButton(
            frame_etapa2,
            text="ResumoSoE",
            fg_color="#4B5563",
            command=lambda: self.carregar_gaia("resumosoe", self.btn_resumosoe),
        )
        self.btn_resumosoe.grid(row=2, column=0, padx=(15, 5), pady=(0, 15), sticky="ew")

        self.btn_nuvens = ctk.CTkButton(
            frame_etapa2,
            text="Nuvens",
            fg_color="#4B5563",
            command=lambda: self.carregar_gaia("nuvens", self.btn_nuvens),
        )
        self.btn_nuvens.grid(row=2, column=1, padx=5, pady=(0, 15), sticky="ew")

        self.btn_resultado = ctk.CTkButton(
            frame_etapa2,
            text="Resultado",
            fg_color="#4B5563",
            command=lambda: self.carregar_gaia("resultado", self.btn_resultado),
        )
        self.btn_resultado.grid(row=2, column=2, padx=5, pady=(0, 15), sticky="ew")

        self.btn_restricao = ctk.CTkButton(
            frame_etapa2,
            text="Restrição",
            fg_color="#4B5563",
            state="disabled",
            command=lambda: self.carregar_gaia("restricao", self.btn_restricao),
        )
        self.btn_restricao.grid(row=2, column=3, padx=(5, 15), pady=(0, 15), sticky="ew")

        # ================= ETAPA 3: AÇÕES DE TRATAMENTO =================
        frame_etapa3 = ctk.CTkFrame(self)
        frame_etapa3.grid(row=3, column=0, padx=20, pady=8, sticky="ew")
        frame_etapa3.grid_columnconfigure((0, 1, 2), weight=1)

        ctk.CTkLabel(
            frame_etapa3,
            text="3. Execução do Fluxo",
            font=ctk.CTkFont(size=14, weight="bold"),
        ).grid(row=0, column=0, columnspan=3, padx=15, pady=(10, 5), sticky="w")

        self.btn_fase1 = ctk.CTkButton(
            frame_etapa3,
            text="1. Tratativa Inicial",
            command=lambda: self.executar_em_thread(self.acao_primeira_analise, "Tratativa Inicial"),
        )
        self.btn_fase1.grid(row=1, column=0, padx=(15, 5), pady=5, sticky="ew")

        self.btn_prox = ctk.CTkButton(
            frame_etapa3,
            text="2. Próximo Acesso",
            command=lambda: self.executar_em_thread(self.acao_proximo_acesso, "Próximo Acesso"),
        )
        self.btn_prox.grid(row=1, column=1, padx=5, pady=5, sticky="ew")

        self.btn_ant = ctk.CTkButton(
            frame_etapa3,
            text="3. Acesso Anterior",
            command=lambda: self.executar_em_thread(self.acao_acesso_anterior, "Acesso Anterior"),
        )
        self.btn_ant.grid(row=1, column=2, padx=(5, 15), pady=5, sticky="ew")

        self.btn_precificar = ctk.CTkButton(
            frame_etapa3,
            text="4. Precificar SEVs",
            command=lambda: self.executar_em_thread(self.acao_precificar, "Precificação"),
        )
        self.btn_precificar.grid(row=2, column=0, padx=(15, 5), pady=(5, 15), sticky="ew")

        self.btn_bbip = ctk.CTkButton(
            frame_etapa3,
            text="5. Rodar Backbone (Selenium)",
            fg_color="#D97706",
            hover_color="#B45309",
            command=lambda: self.executar_em_thread(self.acao_backbone, "Backbone"),
        )
        self.btn_bbip.grid(row=2, column=1, padx=5, pady=(5, 15), sticky="ew")

        self.btn_fechar = ctk.CTkButton(
            frame_etapa3,
            text="6. Gerar Fechamento",
            fg_color="#15803D",
            hover_color="#166534",
            command=lambda: self.executar_em_thread(self.acao_fechar, "Fechamento"),
        )
        self.btn_fechar.grid(row=2, column=2, padx=(5, 15), pady=(5, 15), sticky="ew")

        # ================= LOG DE EXECUÇÃO =================
        frame_log = ctk.CTkFrame(self)
        frame_log.grid(row=4, column=0, padx=20, pady=(8, 15), sticky="nsew")
        frame_log.grid_columnconfigure(0, weight=1)
        frame_log.grid_rowconfigure(1, weight=1)

        ctk.CTkLabel(
            frame_log,
            text="Status / Log de Atividades:",
            font=ctk.CTkFont(size=12, weight="bold"),
        ).grid(row=0, column=0, padx=15, pady=(8, 2), sticky="w")

        self.txt_log = ctk.CTkTextbox(frame_log, height=110, state="disabled")
        self.txt_log.grid(row=1, column=0, padx=15, pady=(0, 12), sticky="nsew")

        self.log("Sistema pronto. Selecione a base TEIA ou carregue um arquivo 04_PADRAO.")

    # ================= MÉTODOS AUXILIARES =================
    def log(self, mensagem):
        self.txt_log.configure(state="normal")
        self.txt_log.insert("end", f"> {mensagem}\n")
        self.txt_log.see("end")
        self.txt_log.configure(state="disabled")

    def alternar_botao_restricao(self):
        if self.var_has_restricao.get() == "S":
            self.btn_restricao.configure(state="normal")
        else:
            self.btn_restricao.configure(state="disabled", fg_color="#4B5563")
            self.dfs_gaia["restricao"] = None

    def selecionar_e_tratar_teia(self):
        arquivo = filedialog.askopenfilename(
            title="Selecione o CSV de extração do TEIA",
            filetypes=[("Arquivos CSV", "*.csv"), ("Todos os arquivos", "*.*")],
        )
        if not arquivo:
            return

        def tarefa():
            self.log(f"Processando arquivo TEIA: {Path(arquivo).name}...")
            TratamentoTeia(sevs_teia=arquivo, remove_sevs=self.var_remove_sev.get())
            self.caminho_teia = arquivo
            self.caminho_04 = Path(__file__).parent / "04_PADRAO.xlsx"
            self.btn_teia.configure(fg_color="#15803D")
            self.log("Arquivos '04_PADRAO.xlsx' e 'atendimento_gaia.xlsx' gerados com sucesso!")

        self.executar_em_thread(tarefa, "Tratamento TEIA")

    def selecionar_arquivo_padrao(self):
        arquivo = filedialog.askopenfilename(
            title="Selecione o arquivo 04_PADRAO.xlsx",
            filetypes=[("Planilhas Excel", "*.xlsx")],
        )
        if arquivo:
            self.caminho_04 = Path(arquivo)
            self.btn_padrao.configure(fg_color="#15803D")
            self.log(f"Arquivo base definido: {self.caminho_04.name}")

    def carregar_gaia(self, tipo, botao):
        arquivo = filedialog.askopenfilename(
            title=f"Selecione o arquivo {tipo.upper()}",
            filetypes=[("Arquivos CSV/TXT", "*.csv *.txt"), ("Todos", "*.*")],
        )
        if not arquivo:
            return

        try:
            self.log(f"Lendo e padronizando {tipo}...")
            if tipo == "resumosoe":
                self.dfs_gaia["resumosoe"] = trata_resumosoe(arquivo)
            elif tipo == "nuvens":
                self.dfs_gaia["nuvens"] = trata_nuvens(arquivo)
            elif tipo == "resultado":
                self.dfs_gaia["resultado"] = trata_resultado(arquivo)
            elif tipo == "restricao":
                self.dfs_gaia["restricao"] = trata_restricao("S", arquivo)

            botao.configure(fg_color="#15803D")
            self.log(f"Arquivo {tipo} carregado com sucesso!")
        except Exception as e:
            self.log(f"ERRO ao ler {tipo}: {e}")
            messagebox.showerror("Erro de Leitura", f"Falha ao processar {tipo}:\n{e}")

    def _obter_restricao_segura(self):
        if self.var_has_restricao.get() == "S":
            if self.dfs_gaia["restricao"] is None:
                raise ValueError("Você marcou que possui restrição, mas não carregou o arquivo.")
            return self.dfs_gaia["restricao"]
        return trata_restricao("N")

    def _validar_arquivos_gaia(self, exigir_resultado=False):
        if not self.caminho_04.exists():
            raise FileNotFoundError("O arquivo '04_PADRAO.xlsx' não foi encontrado.")
        if self.dfs_gaia["resumosoe"] is None or self.dfs_gaia["nuvens"] is None:
            raise ValueError("Carregue os arquivos 'ResumoSoE' e 'Nuvens' antes de continuar.")
        if exigir_resultado and self.dfs_gaia["resultado"] is None:
            raise ValueError("Carregue o arquivo 'Resultado' antes de rodar a Tratativa Inicial.")

    def executar_em_thread(self, funcao, nome_etapa):
        def wrapper():
            try:
                self.log(f"Iniciando: {nome_etapa}...")
                funcao()
                self.log(f"Concluído: {nome_etapa}!")
            except Exception as e:
                self.log(f"ERRO em {nome_etapa}: {e}")
                print(traceback.format_exc())
                messagebox.showerror("Erro na Execução", str(e))

        threading.Thread(target=wrapper, daemon=True).start()

    # ================= AÇÕES DO FLUXO =================
    def acao_primeira_analise(self):
        self._validar_arquivos_gaia(exigir_resultado=True)
        restricao = self._obter_restricao_segura()
        primeira_analise(
            caminho_04=self.caminho_04,
            nuvens=self.dfs_gaia["nuvens"],
            resumosoe=self.dfs_gaia["resumosoe"],
            restricao=restricao,
            resultado=self.dfs_gaia["resultado"],
        )

    def acao_proximo_acesso(self):
        self._validar_arquivos_gaia()
        restricao = self._obter_restricao_segura()
        proximo_acesso(
            caminho_04=self.caminho_04,
            nuvens=self.dfs_gaia["nuvens"],
            resumosoe=self.dfs_gaia["resumosoe"],
            restricao=restricao,
        )

    def acao_acesso_anterior(self):
        self._validar_arquivos_gaia()
        restricao = self._obter_restricao_segura()
        acesso_anterior(
            caminho_04=self.caminho_04,
            nuvens=self.dfs_gaia["nuvens"],
            resumosoe=self.dfs_gaia["resumosoe"],
            restricao=restricao,
        )

    def acao_precificar(self):
        if not self.caminho_04.exists():
            raise FileNotFoundError("Arquivo '04_PADRAO.xlsx' não encontrado.")
        precificar_sevs(caminho_04=self.caminho_04)

    def acao_backbone(self):
        if not self.caminho_04.exists():
            raise FileNotFoundError("Arquivo '04_PADRAO.xlsx' não encontrado.")
        self.log("Abrindo navegador para Backbone (aguarde o login/carregamento)...")
        rodar_backbone(caminho_04=self.caminho_04)

    def acao_fechar(self):
        if not self.caminho_04.exists():
            raise FileNotFoundError("Arquivo '04_PADRAO.xlsx' não encontrado.")
        fechar_sevs(caminho_04=self.caminho_04,caminho_teia=self.caminho_teia)
        self.log("Arquivo 'fechamento_lote_semiauto.csv' salvo na pasta do projeto!")


if __name__ == "__main__":
    app = AppNFV()
    app.mainloop()
