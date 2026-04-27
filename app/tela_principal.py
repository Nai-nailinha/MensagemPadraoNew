import customtkinter as ctk
import sys
from pathlib import Path
from tkinter import messagebox
from PIL import Image
from app.janela_templates import JanelaTemplates
from app.janela_grupos import JanelaGrupos
from dados.repositorio_templates import carregar_templates
from dados.repositorio_grupos import carregar_grupos
from dados.repositorio_sistemas import carregar_sistemas
from dados.caminhos import CAMINHO_ICONE, CAMINHO_LOGO_AXIA
from servicos.servico_mensagem import gerar_mensagem, obter_campos_obrigatorios
from dados.repositorio_permissoes import usuario_eh_admin
from app.janela_admins import JanelaAdmins
from utils.janela import posicionar_janela_responsiva
from utils.janela import restaurar_posicao_janela, salvar_posicao_janela


ctk.set_appearance_mode("light")
ctk.set_default_color_theme("blue")


class AppMensagemPadrao:
    """
    Tela principal do sistema.
    """

    def __init__(self):
        self.root = ctk.CTk()
        self.root.title("Mensagem Padrão")
        self._feedback_after_id = None
        self.root.protocol("WM_DELETE_WINDOW", self._ao_fechar)

        if not restaurar_posicao_janela(self.root):
            posicionar_janela_responsiva(self.root, largura_pct=0.44, altura_pct=1.10)

        try:
            if CAMINHO_ICONE.exists():
                self.root.iconbitmap(str(CAMINHO_ICONE))
        except Exception:
            pass

        self.df_templates, status_templates = carregar_templates()
        self.df_grupos, status_grupos = carregar_grupos()
        self.df_sistemas, status_sistemas = carregar_sistemas()

        self.status_templates = status_templates
        self.status_grupos = status_grupos
        self.status_sistemas = status_sistemas

        self.df_templates_filtrados = self.df_templates.copy()
        self.df_grupos_filtrados = self.df_grupos.copy()
        self.df_sistemas_filtrados = self.df_sistemas.copy()

        self.filtro_origem_atual = "Todos"
        self.filtro_sistema_busca = ""
        self.sistema_selecionado = ""
        self.template_visivel = False

        self.mapa_templates_combo = {}
        self.mapa_grupos_combo = {}
        self.mapa_sistemas_combo = {}

        self._montar_layout()
        self._aplicar_filtros()

        self.root.update_idletasks()
        self._definir_feedback(
            self._montar_feedback_carga(
                self.status_templates,
                self.status_grupos,
                self.status_sistemas,
            ),
            tipo="info",
            duracao_ms=3000,
        )

    def _montar_layout(self):
        self.root.grid_columnconfigure(0, weight=1, uniform="colunas")
        self.root.grid_columnconfigure(1, weight=1, uniform="colunas")
        self.root.grid_rowconfigure(1, weight=1)

        self.cabecalho = ctk.CTkFrame(self.root, corner_radius=16)
        self.cabecalho.grid(row=0, column=0, columnspan=2, sticky="ew", padx=16, pady=(16, 8))
        self.cabecalho.grid_columnconfigure(1, weight=1)

        imagem_logo = Image.open(CAMINHO_LOGO_AXIA)

        self.logo_axia = ctk.CTkImage(
            light_image=imagem_logo,
            dark_image=imagem_logo,
            size=(101, 60)
        )

        self.label_logo = ctk.CTkLabel(
            self.cabecalho,
            image=self.logo_axia,
            text=""
        )
        self.label_logo.grid(row=0, column=0, padx=(16, 12), pady=10)

        self.frame_titulo = ctk.CTkFrame(self.cabecalho, fg_color="transparent")
        self.frame_titulo.grid(row=0, column=1, sticky="w", pady=10)

        self.titulo = ctk.CTkLabel(
            self.frame_titulo,
            text="Mensagem Padrão",
            font=ctk.CTkFont(size=22, weight="bold"),
        )
        self.titulo.pack(anchor="w")

        self.subtitulo = ctk.CTkLabel(
            self.frame_titulo,
            text="Versão 2 • base refatorada",
            font=ctk.CTkFont(size=12),
        )
        self.subtitulo.pack(anchor="w")

        self.painel_esquerdo = ctk.CTkScrollableFrame(self.root, corner_radius=16)
        self.painel_esquerdo.grid(row=1, column=0, sticky="nsew", padx=(16, 8), pady=(8, 16))

        self.painel_direito = ctk.CTkFrame(self.root, corner_radius=16)
        self.painel_direito.grid(row=1, column=1, sticky="nsew", padx=(8, 16), pady=(8, 16))

        self.painel_esquerdo.grid_columnconfigure(0, weight=1)
        self.painel_direito.grid_columnconfigure(0, weight=1)
        self.painel_direito.grid_rowconfigure(3, weight=1)

        self._montar_painel_esquerdo()
        self._montar_painel_direito()

    def _montar_painel_esquerdo(self):
        linha = 0

        ctk.CTkLabel(
            self.painel_esquerdo,
            text="Origem dos templates",
            font=ctk.CTkFont(size=13, weight="bold"),
        ).grid(row=linha, column=0, sticky="w", padx=16, pady=(0, 3))
        linha += 1

        self.segmento_origem = ctk.CTkSegmentedButton(
            self.painel_esquerdo,
            values=["Todos", "Geral", "Local"],
            command=self._ao_alterar_filtro_origem,
        )
        self.segmento_origem.grid(row=linha, column=0, sticky="ew", padx=16, pady=(0, 3))
        self.segmento_origem.set("Todos")
        linha += 1

        ctk.CTkLabel(
            self.painel_esquerdo,
            text="Pesquisar sistema",
            font=ctk.CTkFont(size=13, weight="bold"),
        ).grid(row=linha, column=0, sticky="w", padx=16, pady=(0, 1))
        linha += 1

        self.entry_busca_sistema = ctk.CTkEntry(
            self.painel_esquerdo,
            height=30,
            placeholder_text="Digite parte do nome do sistema",
        )
        self.entry_busca_sistema.grid(row=linha, column=0, sticky="ew", padx=16, pady=(0, 3))
        self.entry_busca_sistema.bind("<KeyRelease>", self._ao_digitar_busca_sistema)
        linha += 1

        ctk.CTkLabel(
            self.painel_esquerdo,
            text="Sistema",
            font=ctk.CTkFont(size=13, weight="bold"),
        ).grid(row=linha, column=0, sticky="w", padx=16, pady=(0, 1))
        linha += 1

        self.combo_sistema = ctk.CTkComboBox(
            self.painel_esquerdo,
            values=[""],
            command=self._ao_selecionar_sistema,
            height=30,
        )
        self.combo_sistema.grid(row=linha, column=0, sticky="ew", padx=16, pady=(0, 3))
        linha += 1

        ctk.CTkLabel(
            self.painel_esquerdo,
            text="Template",
            font=ctk.CTkFont(size=13, weight="bold"),
        ).grid(row=linha, column=0, sticky="w", padx=16, pady=(0, 1))
        linha += 1

        self.combo_template = ctk.CTkComboBox(
            self.painel_esquerdo,
            values=[""],
            command=self._ao_selecionar_template,
            height=30,
        )
        self.combo_template.grid(row=linha, column=0, sticky="ew", padx=16, pady=(0, 3))
        linha += 1

        self.label_grupo = self._criar_label_campo("Grupo", linha)
        linha += 1
        self.combo_grupo = ctk.CTkComboBox(self.painel_esquerdo, values=[""], height=30)
        self.combo_grupo.grid(row=linha, column=0, sticky="ew", padx=16, pady=(0, 3))
        linha += 1

        self.label_cliente = self._criar_label_campo("Nome do Cliente", linha)
        linha += 1
        self.entry_cliente = self._criar_entry_campo(linha)
        linha += 1

        self.label_informacao = self._criar_label_campo("Informação", linha)
        linha += 1
        self.entry_informacao = self._criar_entry_campo(linha)
        linha += 1

        self.label_informacao2 = self._criar_label_campo("Informação 2", linha)
        linha += 1
        self.entry_informacao2 = self._criar_entry_campo(linha)
        linha += 1

        self.label_informacao3 = self._criar_label_campo("Informação 3", linha)
        linha += 1
        self.entry_informacao3 = self._criar_entry_campo(linha)
        linha += 1

        self.label_status = self._criar_label_campo("Status", linha)
        linha += 1
        self.entry_status = self._criar_entry_campo(linha)
        linha += 1

        self.label_responsavel = self._criar_label_campo("Responsável", linha)
        linha += 1
        self.entry_responsavel = self._criar_entry_campo(linha)

    def _ao_fechar(self):
        salvar_posicao_janela(self.root)
        self.root.destroy()

    def _abrir_janela_admins(self):
        JanelaAdmins(self.root, callback_atualizar=self._recarregar_dados)

    def _montar_painel_direito(self):
        self.painel_direito.grid_rowconfigure(3, weight=1)

        ctk.CTkLabel(
            self.painel_direito,
            text="Template original",
            font=ctk.CTkFont(size=13, weight="bold"),
        ).grid(row=0, column=0, sticky="w", padx=16, pady=(12, 3))

        self.texto_template = ctk.CTkTextbox(
            self.painel_direito,
            height=120,
            wrap="word"
        )
        self.texto_template.grid(row=1, column=0, sticky="ew", padx=16, pady=(0, 8))
        self.texto_template.configure(state="disabled")

        ctk.CTkLabel(
            self.painel_direito,
            text="Mensagem gerada",
            font=ctk.CTkFont(size=13, weight="bold"),
        ).grid(row=2, column=0, sticky="w", padx=16, pady=(0, 3))

        self.texto_resultado = ctk.CTkTextbox(
            self.painel_direito,
            height=180,
            wrap="word"
        )
        self.texto_resultado.grid(row=3, column=0, sticky="nsew", padx=16, pady=(0, 8))

        self.frame_acoes = ctk.CTkFrame(self.painel_direito, fg_color="transparent")
        self.frame_acoes.grid(row=4, column=0, sticky="ew", padx=16, pady=(0, 8))
        self.frame_acoes.grid_columnconfigure((0, 1, 2), weight=1)

        self.botao_gerar = ctk.CTkButton(
            self.frame_acoes,
            text="Gerar mensagem",
            command=self._gerar_mensagem,
            height=34,
            fg_color="#16a34a",
            hover_color="#15803d",
        )
        self.botao_gerar.grid(row=0, column=0, sticky="ew", padx=4)

        self.botao_copiar = ctk.CTkButton(
            self.frame_acoes,
            text="Copiar",
            command=self._copiar_mensagem,
            height=34,
            fg_color="#cda1f7",
            hover_color="#cda1f7",
        )
        self.botao_copiar.grid(row=0, column=1, sticky="ew", padx=4)

        self.botao_exibir_template = ctk.CTkButton(
            self.frame_acoes,
            text="Exibir template",
            command=self._alternar_template,
            height=34,
            fg_color="#ffb758",
            hover_color="#ffb758",
        )
        self.botao_exibir_template.grid(row=0, column=2, sticky="ew", padx=4)

        self.frame_admin = ctk.CTkFrame(self.painel_direito, fg_color="transparent")
        self.frame_admin.grid(row=5, column=0, sticky="ew", padx=16, pady=(0, 8))
        self.frame_admin.grid_columnconfigure((0, 1, 2), weight=1)

        self.botao_recarregar = ctk.CTkButton(
            self.frame_admin,
            text="Atualizar",
            command=self._recarregar_dados,
            height=34,
            fg_color="#a9bd96",
            hover_color="#a9bd96",
        )
        self.botao_recarregar.grid(row=0, column=0, sticky="ew", padx=(0, 4))

        self.botao_templates = ctk.CTkButton(
            self.frame_admin,
            text="Templates",
            command=self._abrir_janela_templates,
            height=34,
        )
        self.botao_templates.grid(row=0, column=1, sticky="ew", padx=4)

        self.botao_grupos = ctk.CTkButton(
            self.frame_admin,
            text="Grupos",
            command=self._abrir_janela_grupos,
            height=34,
        )
        self.botao_grupos.grid(row=0, column=2, sticky="ew", padx=(4, 0))

        if usuario_eh_admin():
            self.botao_admins = ctk.CTkButton(
                self.painel_direito,
                text="Gerenciar administradores",
                command=self._abrir_janela_admins,
                height=32,
            )
            self.botao_admins.grid(row=6, column=0, sticky="ew", padx=16, pady=(0, 8))

        self.label_feedback = ctk.CTkLabel(
            self.painel_direito,
            text="",
            font=ctk.CTkFont(size=13),
        )
        self.label_feedback.grid(row=7, column=0, sticky="w", padx=16, pady=(0, 12))

        self.texto_template.grid_remove()

    def _criar_label_campo(self, texto, linha):
        label = ctk.CTkLabel(
            self.painel_esquerdo,
            text=texto,
            font=ctk.CTkFont(size=13, weight="bold"),
            text_color="#111827",
        )
        label.grid(row=linha, column=0, sticky="w", padx=16, pady=(0, 3))
        return label

    def _criar_entry_campo(self, linha):
        entry = ctk.CTkEntry(self.painel_esquerdo, height=32)
        entry.grid(row=linha, column=0, sticky="ew", padx=16, pady=(0, 8))
        return entry

    def _definir_feedback(self, mensagem, tipo="info", duracao_ms=None):
        cores = {
            "sucesso": "green",
            "info": "blue",
            "alerta": "orange",
            "erro": "red",
        }
        icones = {
            "sucesso": "✅",
            "info": "ℹ️",
            "alerta": "⚠️",
            "erro": "❌",
        }

        cor = cores.get(tipo, "white")
        icone = icones.get(tipo, "ℹ️")

        texto_final = f"{icone} {mensagem}" if mensagem else ""
        self.label_feedback.configure(text=texto_final, text_color=cor)

        if self._feedback_after_id is not None:
            try:
                self.root.after_cancel(self._feedback_after_id)
            except Exception:
                pass
            self._feedback_after_id = None

        if mensagem and duracao_ms:
            self._feedback_after_id = self.root.after(
                duracao_ms,
                self._limpar_feedback
            )

    def _limpar_feedback(self):
        self.label_feedback.configure(text="")
        self._feedback_after_id = None

    def _resetar_rotulos_campos(self):
        cor_padrao = "#111827"
        mapa_rotulos = {
            "[GRUPO]": (self.label_grupo, "Grupo"),
            "[CLIENTE]": (self.label_cliente, "Nome do Cliente"),
            "[INFORMACAO]": (self.label_informacao, "Informação"),
            "[INFORMACAO2]": (self.label_informacao2, "Informação 2"),
            "[INFORMACAO3]": (self.label_informacao3, "Informação 3"),
            "[STATUS]": (self.label_status, "Status"),
            "[RESPONSAVEL]": (self.label_responsavel, "Responsável"),
        }

        for _, (label, texto_base) in mapa_rotulos.items():
            label.configure(text=texto_base, text_color=cor_padrao)

    def _atualizar_indicacao_obrigatorios(self):
        self._resetar_rotulos_campos()

        template_selecionado = self.combo_template.get().strip()
        if not template_selecionado:
            return

        obrigatorios = obter_campos_obrigatorios(
            self.df_templates_filtrados,
            template_selecionado
        )

        mapa_rotulos = {
            "[GRUPO]": (self.label_grupo, "Grupo"),
            "[CLIENTE]": (self.label_cliente, "Nome do Cliente"),
            "[INFORMACAO]": (self.label_informacao, "Informação"),
            "[INFORMACAO2]": (self.label_informacao2, "Informação 2"),
            "[INFORMACAO3]": (self.label_informacao3, "Informação 3"),
            "[STATUS]": (self.label_status, "Status"),
            "[RESPONSAVEL]": (self.label_responsavel, "Responsável"),
        }

        for placeholder in obrigatorios:
            dados_rotulo = mapa_rotulos.get(placeholder)
            if not dados_rotulo:
                continue

            label, texto_base = dados_rotulo
            label.configure(text=f"{texto_base} *")

    def _destacar_campos_faltantes(self, campos_faltantes):
        mapa_labels = {
            "[GRUPO]": self.label_grupo,
            "[CLIENTE]": self.label_cliente,
            "[INFORMACAO]": self.label_informacao,
            "[INFORMACAO2]": self.label_informacao2,
            "[INFORMACAO3]": self.label_informacao3,
            "[STATUS]": self.label_status,
            "[RESPONSAVEL]": self.label_responsavel,
        }

        for campo in campos_faltantes:
            label = mapa_labels.get(campo)
            if label:
                label.configure(text_color="#dc2626")

    def _normalizar_texto_filtro(self, valor):
        return str(valor).strip().casefold()

    def _ao_alterar_filtro_origem(self, valor):
        self.filtro_origem_atual = valor
        self.sistema_selecionado = ""
        self._aplicar_filtros()

    def _ao_digitar_busca_sistema(self, _evento=None):
        self.filtro_sistema_busca = self.entry_busca_sistema.get().strip()
        self.sistema_selecionado = ""
        self._aplicar_filtros()

    def _ao_selecionar_sistema(self, valor):
        self.sistema_selecionado = str(valor).strip()
        self._aplicar_filtros(manter_sistema=True)

    def _aplicar_filtros(self, manter_sistema=False):
        df_templates_base = self.df_templates.copy()
        df_grupos_base = self.df_grupos.copy()
        df_sistemas_base = self.df_sistemas.copy()

        if self.filtro_origem_atual == "Todos":
            df_templates_origem = df_templates_base.copy()
            self.df_grupos_filtrados = df_grupos_base.copy()
            df_sistemas_origem = df_sistemas_base.copy()
        else:
            df_templates_origem = df_templates_base[
                df_templates_base["Origem"].fillna("").astype(str).str.strip() == self.filtro_origem_atual
            ].copy()

            self.df_grupos_filtrados = df_grupos_base[
                df_grupos_base["Origem"].fillna("").astype(str).str.strip() == self.filtro_origem_atual
            ].copy()

            df_sistemas_origem = df_sistemas_base[
                df_sistemas_base["Origem"].fillna("").astype(str).str.strip() == self.filtro_origem_atual
            ].copy()

        if "Sistema" not in df_sistemas_origem.columns:
            df_sistemas_origem["Sistema"] = ""

        self.df_sistemas_filtrados = df_sistemas_origem.copy()

        busca = self._normalizar_texto_filtro(self.filtro_sistema_busca)
        sistemas_unicos = []

        for sistema in self.df_sistemas_filtrados["Sistema"].fillna("").astype(str):
            nome = sistema.strip()
            if not nome:
                continue

            if busca and busca not in self._normalizar_texto_filtro(nome):
                continue

            if nome not in sistemas_unicos:
                sistemas_unicos.append(nome)

        sistemas_unicos.sort(key=lambda x: x.casefold())
        self.mapa_sistemas_combo = {nome: nome for nome in sistemas_unicos}
        self.combo_sistema.configure(values=sistemas_unicos if sistemas_unicos else [""])

        if manter_sistema and self.sistema_selecionado in sistemas_unicos:
            self.combo_sistema.set(self.sistema_selecionado)
        elif busca and sistemas_unicos:
            self.sistema_selecionado = sistemas_unicos[0]
            self.combo_sistema.set(sistemas_unicos[0])
        else:
            self.combo_sistema.set("")
            self.sistema_selecionado = ""

        if "Sistema" not in df_templates_origem.columns:
            df_templates_origem["Sistema"] = ""

        if self.sistema_selecionado:
            self.df_templates_filtrados = df_templates_origem[
                df_templates_origem["Sistema"].fillna("").astype(str).str.strip() == self.sistema_selecionado
            ].copy()
        else:
            self.df_templates_filtrados = df_templates_origem.copy()

        self.mapa_templates_combo = {}
        valores_templates = []

        for _, linha in self.df_templates_filtrados.iterrows():
            nome = str(linha.get("Template", "")).strip()
            if nome and nome not in self.mapa_templates_combo:
                self.mapa_templates_combo[nome] = linha.to_dict()
                valores_templates.append(nome)

        self.mapa_grupos_combo = {}
        valores_grupos = []

        for _, linha in self.df_grupos_filtrados.iterrows():
            nome = str(linha.get("Grupo", "")).strip()
            if nome and nome not in self.mapa_grupos_combo:
                self.mapa_grupos_combo[nome] = linha.to_dict()
                valores_grupos.append(nome)

        valores_templates.sort(key=lambda x: x.casefold())
        valores_grupos.sort(key=lambda x: x.casefold())

        self.combo_template.configure(values=valores_templates if valores_templates else [""])
        self.combo_grupo.configure(values=valores_grupos if valores_grupos else [""])

        self.combo_template.set("")
        self.combo_grupo.set("")

        self._resetar_rotulos_campos()

        self.texto_template.configure(state="normal")
        self.texto_template.delete("1.0", "end")
        self.texto_template.configure(state="disabled")

        self.texto_resultado.delete("1.0", "end")

        if self.template_visivel:
            self.texto_template.grid_remove()
            self.botao_exibir_template.configure(text="Exibir template")
            self.template_visivel = False

    def _ao_selecionar_template(self, _valor_selecionado):
        self._atualizar_preview_template()
        self._atualizar_indicacao_obrigatorios()
        self._definir_feedback("")

    def _atualizar_preview_template(self):
        template_selecionado = self.combo_template.get().strip()

        if not template_selecionado:
            self.texto_template.configure(state="normal")
            self.texto_template.delete("1.0", "end")
            self.texto_template.configure(state="disabled")
            return

        dados_template = self.mapa_templates_combo.get(template_selecionado)
        if not dados_template:
            return

        mensagem_base = str(dados_template.get("Message", "")).strip()

        self.texto_template.configure(state="normal")
        self.texto_template.delete("1.0", "end")
        self.texto_template.insert("1.0", mensagem_base)
        self.texto_template.configure(state="disabled")

    def _alternar_template(self):
        template_selecionado = self.combo_template.get().strip()

        if not template_selecionado:
            messagebox.showerror("Erro", "Selecione um template primeiro.")
            return

        self._atualizar_preview_template()

        if self.template_visivel:
            self.texto_template.grid_remove()
            self.botao_exibir_template.configure(text="Exibir template")
            self.template_visivel = False
        else:
            self.texto_template.grid()
            self.botao_exibir_template.configure(text="Ocultar template")
            self.template_visivel = True

    def _gerar_mensagem(self):
        self._resetar_rotulos_campos()
        self._atualizar_indicacao_obrigatorios()
        self._definir_feedback("")

        template_selecionado = self.combo_template.get().strip()
        if not template_selecionado:
            messagebox.showerror("Erro", "Selecione um template.")
            return

        df_template_especifico = self.df_templates_filtrados[
            self.df_templates_filtrados["Template"].fillna("").astype(str).str.strip() == template_selecionado
        ].copy()

        if df_template_especifico.empty:
            messagebox.showerror("Erro", "Template selecionado não encontrado.")
            return

        valores_campos = {
            "[CLIENTE]": self.entry_cliente.get().strip(),
            "[INFORMACAO]": self.entry_informacao.get().strip(),
            "[INFORMACAO2]": self.entry_informacao2.get().strip(),
            "[INFORMACAO3]": self.entry_informacao3.get().strip(),
            "[GRUPO]": self.combo_grupo.get().strip(),
            "[STATUS]": self.entry_status.get().strip(),
            "[RESPONSAVEL]": self.entry_responsavel.get().strip(),
        }

        resultado = gerar_mensagem(
            df_templates=df_template_especifico,
            template_selecionado=template_selecionado,
            valores_campos=valores_campos,
        )

        if not resultado.sucesso:
            self._destacar_campos_faltantes(resultado.campos_faltantes or [])
            messagebox.showerror("Erro", resultado.erro)
            return

        self.texto_resultado.delete("1.0", "end")
        self.texto_resultado.insert("1.0", resultado.mensagem or "")
        self._definir_feedback(
            "Mensagem gerada com sucesso.",
            tipo="sucesso",
            duracao_ms=2500
        )

    def _copiar_mensagem(self):
        mensagem = self.texto_resultado.get("1.0", "end").strip()

        if not mensagem:
            self._definir_feedback("Nada para copiar.", tipo="erro", duracao_ms=2500)
            return

        self.root.clipboard_clear()
        self.root.clipboard_append(mensagem)
        self._definir_feedback(
            "Mensagem copiada com sucesso.",
            tipo="sucesso",
            duracao_ms=2500
        )

    def _abrir_janela_grupos(self):
        JanelaGrupos(self.root, callback_atualizar=self._recarregar_dados)

    def _abrir_janela_templates(self):
        JanelaTemplates(self.root, callback_atualizar=self._recarregar_dados)

    def _montar_feedback_carga(self, status_templates, status_grupos, status_sistemas):
        mensagens = []

        if status_templates == "cache":
            mensagens.append("templates em cache")
        elif status_templates == "vazio":
            mensagens.append("templates gerais indisponíveis")

        if status_grupos == "cache":
            mensagens.append("grupos em cache")
        elif status_grupos == "vazio":
            mensagens.append("grupos gerais indisponíveis")

        if status_sistemas == "cache":
            mensagens.append("sistemas em cache")
        elif status_sistemas == "vazio":
            mensagens.append("sistemas gerais indisponíveis")

        if not mensagens:
            return "Dados carregados."

        return "; ".join(mensagens) + "."

    def _recarregar_dados(self):
        self.df_templates, self.status_templates = carregar_templates()
        self.df_grupos, self.status_grupos = carregar_grupos()
        self.df_sistemas, self.status_sistemas = carregar_sistemas()

        self.df_templates_filtrados = self.df_templates.copy()
        self.df_grupos_filtrados = self.df_grupos.copy()
        self.df_sistemas_filtrados = self.df_sistemas.copy()

        self.filtro_sistema_busca = ""
        self.sistema_selecionado = ""

        self.entry_busca_sistema.delete(0, "end")

        self._aplicar_filtros()

        self.texto_template.configure(state="normal")
        self.texto_template.delete("1.0", "end")
        self.texto_template.configure(state="disabled")
        self.texto_template.grid_remove()

        self.template_visivel = False
        self.botao_exibir_template.configure(text="Exibir template")

        self.texto_resultado.delete("1.0", "end")

        self._definir_feedback(
            self._montar_feedback_carga(
                self.status_templates,
                self.status_grupos,
                self.status_sistemas,
            ),
            tipo="info",
            duracao_ms=3000
        )

    def executar(self):
        self.root.mainloop()