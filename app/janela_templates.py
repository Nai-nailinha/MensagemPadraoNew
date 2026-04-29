import customtkinter as ctk
import tkinter as tk
from tkinter import messagebox
import pandas as pd

from dados.repositorio_templates import (
    carregar_templates,
    salvar_templates_por_origem,
)
from dados.repositorio_sistemas import (
    carregar_sistemas,
    salvar_sistema,
    excluir_sistema,
    salvar_sistemas_por_origem,
)

from dados.repositorio_permissoes import garantir_validacao_admin, usuario_pode_editar_templates_gerais

from dados.caminhos import CAMINHO_TEMPLATES_LOCAIS
from dados.repositorio_permissoes import usuario_pode_editar_templates_gerais
from utils.janela import posicionar_janela_responsiva

class JanelaTemplates(ctk.CTkToplevel):
    """
    Janela para gerenciar templates:
    - listar
    - adicionar
    - editar
    - excluir
    """

    def __init__(self, master, callback_atualizar=None):
        super().__init__(master)
        self.transient(master)
        self.lift()
        self.focus_force()
        self.grab_set()
        self._feedback_after_id = None
        self.title("Gerenciar Templates")
        posicionar_janela_responsiva(
            self,
            largura_pct=0.42,
            altura_pct=0.86,
            largura_min=760,
            altura_min=720,
            largura_max=900,
            altura_max=860
        )

        self.callback_atualizar = callback_atualizar
        garantir_validacao_admin()
        self.pode_editar_geral = usuario_pode_editar_templates_gerais()
        self.mapa_lista = {}
        self.idx_selecionado = None

        self._garantir_arquivo()

        self.df_templates, self.status_templates = carregar_templates()
        self.df_sistemas, self.status_sistemas = carregar_sistemas()

        self.sistemas_filtrados = []
        self.sistema_selecionado = ""

        self._montar_layout()
        self._novo()
        self._carregar_lista()

    def _garantir_arquivo(self):
        if not CAMINHO_TEMPLATES_LOCAIS.exists():
            CAMINHO_TEMPLATES_LOCAIS.parent.mkdir(parents=True, exist_ok=True)
            df_vazio = pd.DataFrame(
                columns=["Template", "Message", "Obrigatório", "Sistema"]
            )
            df_vazio.to_csv(
                CAMINHO_TEMPLATES_LOCAIS,
                index=False,
                encoding="utf-8-sig"
            )

    def _montar_layout(self):
        self.grid_columnconfigure(1, weight=1)
        self.grid_rowconfigure(0, weight=1)

        self.lista = tk.Listbox(self, width=36)
        self.lista.grid(row=0, column=0, sticky="ns", padx=(10, 5), pady=10)
        self.lista.bind("<<ListboxSelect>>", self._ao_selecionar)

        self.painel = ctk.CTkFrame(self)
        self.painel.grid(row=0, column=1, sticky="nsew", padx=(5, 10), pady=10)
        self.painel.grid_columnconfigure(0, weight=1)
        self.painel.grid_rowconfigure(12, weight=1)

        ctk.CTkLabel(self.painel, text="Nome do Template").grid(
            row=0, column=0, sticky="w", padx=10, pady=(10, 2)
        )

        self.entry_nome = ctk.CTkEntry(self.painel)
        self.entry_nome.grid(row=1, column=0, sticky="ew", padx=10, pady=(0, 10))

        ctk.CTkLabel(self.painel, text="Origem").grid(
            row=2, column=0, sticky="w", padx=10, pady=(0, 2)
        )

        self.segmento_origem = ctk.CTkSegmentedButton(
            self.painel,
            values=["Local", "Geral"],
            command=self._ao_mudar_origem
        )
        self.segmento_origem.grid(row=3, column=0, sticky="ew", padx=10, pady=(0, 10))
        self.segmento_origem.set("Local")

        ctk.CTkLabel(self.painel, text="Pesquisar sistema").grid(
            row=4, column=0, sticky="w", padx=10, pady=(0, 2)
        )

        self.entry_busca_sistema = ctk.CTkEntry(
            self.painel,
            placeholder_text="Digite parte do nome do sistema"
        )
        self.entry_busca_sistema.grid(
            row=5, column=0, sticky="ew", padx=10, pady=(0, 10)
        )
        self.entry_busca_sistema.bind("<KeyRelease>", self._ao_digitar_busca_sistema)

        ctk.CTkLabel(self.painel, text="Sistema").grid(
            row=6, column=0, sticky="w", padx=10, pady=(0, 2)
        )

        self.combo_sistema = ctk.CTkComboBox(
            self.painel,
            values=[""],
            command=self._ao_selecionar_sistema
        )
        self.combo_sistema.grid(row=7, column=0, sticky="ew", padx=10, pady=(0, 8))

        self.frame_botoes_sistema = ctk.CTkFrame(self.painel, fg_color="transparent")
        self.frame_botoes_sistema.grid(row=8, column=0, sticky="ew", padx=10, pady=(0, 10))
        self.frame_botoes_sistema.grid_columnconfigure((0, 1), weight=1)

        self.btn_novo_sistema = ctk.CTkButton(
            self.frame_botoes_sistema,
            text="➕ Criar sistema",
            command=self._cadastrar_sistema_digitado,
            height=34
        )
        self.btn_novo_sistema.grid(row=0, column=0, sticky="ew", padx=(0, 5))

        self.btn_gerenciar_sistemas = ctk.CTkButton(
            self.frame_botoes_sistema,
            text="⚙️ Gerenciar sistemas",
            command=self._abrir_gerenciar_sistemas,
            height=34
        )
        self.btn_gerenciar_sistemas.grid(row=0, column=1, sticky="ew", padx=(5, 0))

        ctk.CTkLabel(
            self.painel,
            text="Campos obrigatórios (separados por vírgula)"
        ).grid(row=9, column=0, sticky="w", padx=10, pady=(0, 2))

        self.entry_obrigatorios = ctk.CTkEntry(self.painel)
        self.entry_obrigatorios.grid(
            row=10, column=0, sticky="ew", padx=10, pady=(0, 10)
        )

        ctk.CTkLabel(self.painel, text="Mensagem").grid(
            row=11, column=0, sticky="w", padx=10, pady=(0, 2)
        )

        self.texto = ctk.CTkTextbox(
            self.painel,
            wrap="word"
        )
        self.texto.grid(row=12, column=0, sticky="nsew", padx=10, pady=(0, 10))

        ctk.CTkLabel(self.painel, text="Placeholders disponíveis").grid(
            row=13, column=0, sticky="w", padx=10, pady=(0, 2)
        )

        self.box_placeholders = ctk.CTkTextbox(self.painel, height=75, wrap="word")
        self.box_placeholders.grid(
            row=14, column=0, sticky="ew", padx=10, pady=(0, 8)
        )

        placeholders_texto = (
            "[CLIENTE]\n"
            "[INFORMACAO]\n"
            "[INFORMACAO2]\n"
            "[INFORMACAO3]\n"
            "[GRUPO]\n"
            "[STATUS]\n"
            "[RESPONSAVEL]"
        )
        self.box_placeholders.insert("1.0", placeholders_texto)

        self.btn_copiar_placeholders = ctk.CTkButton(
            self.painel,
            text="Copiar placeholders",
            command=self._copiar_placeholders,
            height=30
        )
        self.btn_copiar_placeholders.grid(
            row=15, column=0, sticky="ew", padx=10, pady=(0, 10)
        )

        self.label_status = ctk.CTkLabel(
            self.painel,
            text="",
            text_color="orange",
            wraplength=700,
            justify="left"
        )
        self.label_status.grid(row=16, column=0, sticky="w", padx=10, pady=(0, 10))

        self.label_feedback = ctk.CTkLabel(
            self.painel,
            text="",
            font=ctk.CTkFont(size=12),
        )
        self.label_feedback.grid(row=17, column=0, sticky="w", padx=10, pady=(0, 8))

        self.frame_botoes = ctk.CTkFrame(self.painel, fg_color="transparent")
        self.frame_botoes.grid(row=18, column=0, sticky="ew", padx=10, pady=10)
        self.frame_botoes.grid_columnconfigure((0, 1, 2), weight=1)

        self.btn_novo = ctk.CTkButton(
            self.frame_botoes,
            text="Novo",
            command=self._novo,
            height=32
        )
        self.btn_novo.grid(row=0, column=0, sticky="ew", padx=5)

        self.btn_salvar = ctk.CTkButton(
            self.frame_botoes,
            text="Salvar",
            command=self._salvar,
            height=32
        )
        self.btn_salvar.grid(row=0, column=1, sticky="ew", padx=5)

        self.btn_excluir = ctk.CTkButton(
            self.frame_botoes,
            text="Excluir",
            fg_color="#dc2626",
            hover_color="#b91c1c",
            command=self._excluir,
            height=32
        )
        self.btn_excluir.grid(row=0, column=2, sticky="ew", padx=5)

    def _definir_feedback(self, mensagem, tipo="info", duracao_ms=2500):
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

        cor = cores.get(tipo, "blue")
        icone = icones.get(tipo, "ℹ️")

        texto = f"{icone} {mensagem}" if mensagem else ""
        self.label_feedback.configure(text=texto, text_color=cor)

        if self._feedback_after_id is not None:
            try:
                self.after_cancel(self._feedback_after_id)
            except Exception:
                pass
            self._feedback_after_id = None

        if mensagem and duracao_ms:
            self._feedback_after_id = self.after(duracao_ms, self._limpar_feedback)

    def _limpar_feedback(self):
        self.label_feedback.configure(text="")
        self._feedback_after_id = None
    
    def _copiar_placeholders(self):
        texto = self.box_placeholders.get("1.0", "end").strip()
        self.clipboard_clear()
        self.clipboard_append(texto)
        messagebox.showinfo("Sucesso", "Placeholders copiados.")

    def _normalizar_texto(self, valor):
        return str(valor).strip().casefold()

    def _carregar_sistemas_filtrados(self):
        origem = self.segmento_origem.get().strip() or "Local"
        busca = self.entry_busca_sistema.get().strip()

        df = self.df_sistemas.copy()

        if "Origem" not in df.columns:
            df["Origem"] = "Local"

        df = df[df["Origem"].fillna("").astype(str).str.strip() == origem].copy()

        if "Sistema" not in df.columns:
            df["Sistema"] = ""

        sistemas = []

        for sistema in df["Sistema"].fillna("").astype(str):
            nome = sistema.strip()
            if not nome:
                continue

            if busca and self._normalizar_texto(busca) not in self._normalizar_texto(nome):
                continue

            if nome not in sistemas:
                sistemas.append(nome)

        sistemas.sort(key=lambda x: x.casefold())
        self.sistemas_filtrados = sistemas

        self.combo_sistema.configure(values=sistemas if sistemas else [""])

        if not sistemas:
            self.combo_sistema.set("")
            self.sistema_selecionado = ""
            return

        # mantém o selecionado, se ainda existir
        if self.sistema_selecionado in sistemas:
            self.combo_sistema.set(self.sistema_selecionado)
            return

        # se estiver pesquisando, já mostra o primeiro resultado
        if busca:
            self.sistema_selecionado = sistemas[0]
            self.combo_sistema.set(sistemas[0])
        else:
            self.combo_sistema.set("")
            self.sistema_selecionado = ""

    def _ao_digitar_busca_sistema(self, event=None):
        self.sistema_selecionado = ""
        self._carregar_sistemas_filtrados()

    def _ao_selecionar_sistema(self, valor):
        self.sistema_selecionado = str(valor).strip()

    def _ao_mudar_origem(self, valor):
        self.idx_selecionado = None
        self.sistema_selecionado = ""

        self.lista.selection_clear(0, tk.END)

        self.entry_nome.configure(state="normal")
        self.entry_nome.delete(0, "end")

        self.entry_obrigatorios.configure(state="normal")
        self.entry_obrigatorios.delete(0, "end")

        self.texto.configure(state="normal")
        self.texto.delete("1.0", "end")

        self.entry_busca_sistema.configure(state="normal")
        self.entry_busca_sistema.delete(0, "end")

        self.combo_sistema.set("")

        self._carregar_sistemas_filtrados()
        self._carregar_lista()

        if self.pode_editar_geral:
            self.label_status.configure(
                text=f"Modo {valor.lower()} selecionado. Preencha os dados para um novo template."
            )
        else:
            self.label_status.configure(
                text="Modo local selecionado. Preencha os dados para um novo template."
            )

    def _recarregar_sistemas(self):
        self.df_sistemas, self.status_sistemas = carregar_sistemas()
        self._carregar_sistemas_filtrados()

    def _cadastrar_sistema_digitado(self):
        nome_sistema = self.entry_busca_sistema.get().strip()
        origem = self.segmento_origem.get().strip() or "Local"

        if not nome_sistema:
            messagebox.showerror("Erro", "Digite o nome do sistema para cadastrar.")
            return

        if origem == "Geral" and not self.pode_editar_geral:
            messagebox.showerror(
                "Erro",
                "Você não tem permissão para cadastrar sistemas gerais."
            )
            return

        ok, mensagem = salvar_sistema(nome_sistema, origem)

        if not ok:
            self._definir_feedback(mensagem, tipo="alerta")
            return

        self._recarregar_sistemas()
        self.entry_busca_sistema.delete(0, "end")
        self.entry_busca_sistema.insert(0, nome_sistema)
        self.sistema_selecionado = nome_sistema
        self.combo_sistema.set(nome_sistema)

        self._definir_feedback(mensagem, tipo="sucesso")

    def _abrir_gerenciar_sistemas(self):
        JanelaGerenciarSistemas(
            self,
            pode_editar_geral=self.pode_editar_geral,
            callback_salvou=self._ao_sistemas_atualizados
        )

    def _ao_sistemas_atualizados(self):
        sistema_atual = self.combo_sistema.get().strip()
        self._recarregar_sistemas()

        if sistema_atual:
            valores_validos = self.combo_sistema.cget("values")
            if sistema_atual in valores_validos:
                self.sistema_selecionado = sistema_atual
                self.combo_sistema.set(sistema_atual)
            else:
                self.sistema_selecionado = ""
                self.combo_sistema.set("")

        if self.callback_atualizar:
            self.callback_atualizar()

    def _carregar_lista(self):
        self.lista.delete(0, tk.END)
        self.mapa_lista = {}

        origem_selecionada = self.segmento_origem.get().strip() or "Local"

        df = self.df_templates.copy()

        if "Origem" not in df.columns:
            df["Origem"] = "Local"

        df_filtrado = df[
            df["Origem"].fillna("").astype(str).str.strip() == origem_selecionada
        ].copy()

        for idx_original, row in df_filtrado.iterrows():
            nome = str(row.get("Template", "")).strip()
            origem = str(row.get("Origem", "Local")).strip() or "Local"
            sistema = str(row.get("Sistema", "")).strip()

            if not nome:
                continue

            if sistema:
                texto_lista = f"[{origem}] [{sistema}] {nome}"
            else:
                texto_lista = f"[{origem}] {nome}"

            self.lista.insert(tk.END, texto_lista)
            self.mapa_lista[texto_lista] = idx_original

    def _ao_selecionar(self, event=None):
        selecao = self.lista.curselection()
        if not selecao:
            return

        texto_lista = self.lista.get(selecao[0])
        idx = self.mapa_lista.get(texto_lista)
        if idx is None:
            return

        self.idx_selecionado = idx
        linha = self.df_templates.iloc[idx]

        nome = str(linha.get("Template", "")).strip()
        mensagem = str(linha.get("Message", "")).strip()
        origem = str(linha.get("Origem", "Local")).strip() or "Local"
        obrigatorios = str(linha.get("Obrigatório", "")).strip()
        sistema = str(linha.get("Sistema", "")).strip()

        self.entry_nome.configure(state="normal")
        self.entry_nome.delete(0, "end")
        self.entry_nome.insert(0, nome)

        self.segmento_origem.set(origem)

        self.entry_obrigatorios.configure(state="normal")
        self.entry_obrigatorios.delete(0, "end")
        self.entry_obrigatorios.insert(0, obrigatorios)

        self.texto.configure(state="normal")
        self.texto.delete("1.0", "end")
        self.texto.insert("1.0", mensagem)

        self.entry_busca_sistema.configure(state="normal")
        self.entry_busca_sistema.delete(0, "end")
        self.entry_busca_sistema.insert(0, sistema)

        self._carregar_sistemas_filtrados()

        self.sistema_selecionado = sistema
        if sistema:
            self.combo_sistema.set(sistema)
        else:
            self.combo_sistema.set("")

        self._aplicar_permissoes(origem)

    def _novo(self, origem_forcada=None):
        self.idx_selecionado = None
        self.lista.selection_clear(0, tk.END)

        self.entry_nome.configure(state="normal")
        self.entry_nome.delete(0, "end")

        self.entry_obrigatorios.configure(state="normal")
        self.entry_obrigatorios.delete(0, "end")

        self.texto.configure(state="normal")
        self.texto.delete("1.0", "end")

        self.entry_busca_sistema.configure(state="normal")
        self.entry_busca_sistema.delete(0, "end")

        self.sistema_selecionado = ""
        self.combo_sistema.set("")

        origem_destino = origem_forcada or "Local"

        if self.pode_editar_geral:
            self.segmento_origem.configure(state="normal")
            self.segmento_origem.set(origem_destino)
            self.label_status.configure(
                text=f"Modo {origem_destino.lower()} selecionado. Preencha os dados para um novo template."
            )
        else:
            self.segmento_origem.set("Local")
            self.segmento_origem.configure(state="disabled")
            self.label_status.configure(
                text="Modo local selecionado. Preencha os dados para um novo template."
            )

        self.entry_nome.configure(state="normal")
        self.entry_obrigatorios.configure(state="normal")
        self.texto.configure(state="normal")
        self.entry_busca_sistema.configure(state="normal")
        self.combo_sistema.configure(state="normal")
        self.box_placeholders.configure(state="normal")
        self.btn_copiar_placeholders.configure(state="normal")
        self.btn_novo_sistema.configure(state="normal")
        self.btn_gerenciar_sistemas.configure(state="normal")
        self.btn_salvar.configure(state="normal")
        self.btn_excluir.configure(state="normal")

        self._carregar_sistemas_filtrados()

        self.box_placeholders.configure(state="disabled")

    def _aplicar_permissoes(self, origem):
        if origem == "Geral" and not self.pode_editar_geral:
            self.segmento_origem.configure(state="disabled")
            self.entry_nome.configure(state="disabled")
            self.entry_obrigatorios.configure(state="disabled")
            self.texto.configure(state="disabled")
            self.entry_busca_sistema.configure(state="disabled")
            self.combo_sistema.configure(state="disabled")
            self.btn_novo_sistema.configure(state="disabled")
            self.btn_gerenciar_sistemas.configure(state="disabled")
            self.btn_salvar.configure(state="disabled")
            self.btn_excluir.configure(state="disabled")
            self.label_status.configure(
                text="Template geral: somente administradores podem alterar."
            )
        else:
            self.entry_nome.configure(state="normal")
            self.entry_obrigatorios.configure(state="normal")
            self.texto.configure(state="normal")
            self.entry_busca_sistema.configure(state="normal")
            self.combo_sistema.configure(state="normal")
            self.btn_novo_sistema.configure(state="normal")
            self.btn_gerenciar_sistemas.configure(state="normal")
            self.btn_salvar.configure(state="normal")
            self.btn_excluir.configure(state="normal")

            if self.pode_editar_geral:
                self.segmento_origem.configure(state="normal")
                self.label_status.configure(
                    text=f"Template {origem.lower()}: edição liberada."
                )
            else:
                self.segmento_origem.set("Local")
                self.segmento_origem.configure(state="disabled")
                self.label_status.configure(
                    text="Template local: edição liberada."
                )

    def _salvar(self):
        nome = self.entry_nome.get().strip()
        mensagem = self.texto.get("1.0", "end").strip()
        origem = self.segmento_origem.get().strip() or "Local"
        obrigatorios = self.entry_obrigatorios.get().strip()
        sistema = self.combo_sistema.get().strip()

        if not nome or not mensagem:
            messagebox.showerror("Erro", "Preencha nome e mensagem.")
            return

        if origem == "Geral" and not self.pode_editar_geral:
            messagebox.showerror(
                "Erro",
                "Você não tem permissão para alterar templates gerais."
            )
            return

        if self.idx_selecionado is not None:
            linha = self.df_templates.iloc[self.idx_selecionado]
            origem_atual = str(linha.get("Origem", "Local")).strip() or "Local"

            if origem_atual == "Geral" and not self.pode_editar_geral:
                messagebox.showerror(
                    "Erro",
                    "Você não tem permissão para editar templates gerais."
                )
                return

            self.df_templates.loc[self.idx_selecionado, "Template"] = nome
            self.df_templates.loc[self.idx_selecionado, "Message"] = mensagem
            self.df_templates.loc[self.idx_selecionado, "Origem"] = origem
            self.df_templates.loc[self.idx_selecionado, "Obrigatório"] = obrigatorios
            self.df_templates.loc[self.idx_selecionado, "Sistema"] = sistema
        else:
            novo = pd.DataFrame([{
                "Template": nome,
                "Message": mensagem,
                "Origem": origem,
                "Obrigatório": obrigatorios,
                "Sistema": sistema,
            }])
            self.df_templates = pd.concat([self.df_templates, novo], ignore_index=True)

        ok = salvar_templates_por_origem(self.df_templates)

        if not ok and origem == "Geral":
            messagebox.showwarning(
                "Aviso",
                "Não foi possível salvar os templates gerais na pasta de rede."
            )

        self.df_templates, self.status_templates = carregar_templates()

        self._novo()
        self._carregar_lista()

        if self.callback_atualizar:
            self.callback_atualizar()

        self._definir_feedback("Template salvo com sucesso.", tipo="sucesso")

    def _excluir(self):
        if self.idx_selecionado is None:
            messagebox.showwarning("Aviso", "Selecione um template para excluir.")
            return

        linha = self.df_templates.iloc[self.idx_selecionado]
        nome = str(linha.get("Template", "")).strip()
        origem_atual = str(linha.get("Origem", "Local")).strip() or "Local"

        if origem_atual == "Geral" and not self.pode_editar_geral:
            messagebox.showerror(
                "Erro",
                "Você não pode excluir templates gerais."
            )
            return

        confirmar = messagebox.askyesno(
            "Confirmação",
            f"Excluir '{nome}' ({origem_atual})?"
        )
        if not confirmar:
            return

        self.df_templates = self.df_templates.drop(self.idx_selecionado).reset_index(drop=True)

        ok = salvar_templates_por_origem(self.df_templates)

        if not ok and origem_atual == "Geral":
            messagebox.showwarning(
                "Aviso",
                "Não foi possível atualizar os templates gerais na pasta de rede."
            )

        self.df_templates, self.status_templates = carregar_templates()
        self._novo()
        self._carregar_lista()

        if self.callback_atualizar:
            self.callback_atualizar()

        self._definir_feedback("Template excluído com sucesso.", tipo="sucesso")


class JanelaGerenciarSistemas(ctk.CTkToplevel):
    def __init__(self, master, pode_editar_geral=False, callback_salvou=None):
        super().__init__(master)
        self.transient(master)
        self.lift()
        self.focus_force()
        self.grab_set()

        self.title("Gerenciar Sistemas")
        self.geometry("760x470")

        self.pode_editar_geral = pode_editar_geral
        self.callback_salvou = callback_salvou

        self.df_sistemas, self.status_sistemas = carregar_sistemas()
        self.idx_selecionado = None
        self.mapa_lista = {}

        self._montar_layout()
        self._carregar_lista()
        self._novo()

    def _montar_layout(self):
        self.grid_columnconfigure(1, weight=1)
        self.grid_rowconfigure(0, weight=1)

        self.lista = tk.Listbox(self, width=34)
        self.lista.grid(row=0, column=0, sticky="ns", padx=(10, 5), pady=10)
        self.lista.bind("<<ListboxSelect>>", self._ao_selecionar)

        self.painel = ctk.CTkFrame(self)
        self.painel.grid(row=0, column=1, sticky="nsew", padx=(5, 10), pady=10)
        self.painel.grid_columnconfigure(0, weight=1)

        ctk.CTkLabel(self.painel, text="Nome do Sistema").grid(
            row=0, column=0, sticky="w", padx=10, pady=(10, 2)
        )

        self.entry_nome = ctk.CTkEntry(self.painel)
        self.entry_nome.grid(row=1, column=0, sticky="ew", padx=10, pady=(0, 10))

        ctk.CTkLabel(self.painel, text="Origem").grid(
            row=2, column=0, sticky="w", padx=10, pady=(0, 2)
        )

        self.segmento_origem = ctk.CTkSegmentedButton(
            self.painel,
            values=["Local", "Geral"]
        )
        self.segmento_origem.grid(row=3, column=0, sticky="ew", padx=10, pady=(0, 10))
        self.segmento_origem.set("Local")

        self.label_status = ctk.CTkLabel(
            self.painel,
            text="",
            text_color="orange",
            wraplength=420,
            justify="left"
        )
        self.label_status.grid(row=4, column=0, sticky="w", padx=10, pady=(0, 10))

        self.frame_botoes = ctk.CTkFrame(self.painel, fg_color="transparent")
        self.frame_botoes.grid(row=5, column=0, sticky="ew", padx=10, pady=10)
        self.frame_botoes.grid_columnconfigure((0, 1, 2), weight=1)

        self.btn_novo = ctk.CTkButton(
            self.frame_botoes,
            text="Novo",
            command=self._novo
        )
        self.btn_novo.grid(row=0, column=0, sticky="ew", padx=5)

        self.btn_salvar = ctk.CTkButton(
            self.frame_botoes,
            text="Salvar",
            command=self._salvar
        )
        self.btn_salvar.grid(row=0, column=1, sticky="ew", padx=5)

        self.btn_excluir = ctk.CTkButton(
            self.frame_botoes,
            text="Excluir",
            fg_color="#dc2626",
            hover_color="#b91c1c",
            command=self._excluir
        )
        self.btn_excluir.grid(row=0, column=2, sticky="ew", padx=5)

    def _recarregar(self):
        self.df_sistemas, self.status_sistemas = carregar_sistemas()
        self._carregar_lista()

        if self.callback_salvou:
            self.callback_salvou()

    def _carregar_lista(self):
        self.lista.delete(0, tk.END)
        self.mapa_lista = {}

        origem_selecionada = self.segmento_origem.get().strip() or "Local"

        df = self.df_templates.copy()

        if "Origem" not in df.columns:
            df["Origem"] = "Local"

        df_filtrado = df[
            df["Origem"].fillna("").astype(str).str.strip() == origem_selecionada
        ].copy()

        for idx_original, row in df_filtrado.iterrows():
            nome = str(row.get("Template", "")).strip()
            origem = str(row.get("Origem", "Local")).strip() or "Local"
            sistema = str(row.get("Sistema", "")).strip()

            if not nome:
                continue

            if sistema:
                texto_lista = f"[{origem}] [{sistema}] {nome}"
            else:
                texto_lista = f"[{origem}] {nome}"

            self.lista.insert(tk.END, texto_lista)
            self.mapa_lista[texto_lista] = idx_original

    def _ao_selecionar(self, event=None):
        selecao = self.lista.curselection()
        if not selecao:
            return

        texto = self.lista.get(selecao[0])
        idx = self.mapa_lista.get(texto)
        if idx is None:
            return

        self.idx_selecionado = idx
        linha = self.df_sistemas.iloc[idx]

        nome = str(linha.get("Sistema", "")).strip()
        origem = str(linha.get("Origem", "Local")).strip() or "Local"

        self.entry_nome.configure(state="normal")
        self.entry_nome.delete(0, "end")
        self.entry_nome.insert(0, nome)

        self.segmento_origem.set(origem)
        self._aplicar_permissoes(origem)

    def _novo(self):
        self.idx_selecionado = None
        self.lista.selection_clear(0, tk.END)
        self.entry_nome.configure(state="normal")
        self.entry_nome.delete(0, "end")

        self.btn_salvar.configure(state="normal")
        self.btn_excluir.configure(state="normal")

        if self.pode_editar_geral:
            self.segmento_origem.configure(state="normal")
            self.segmento_origem.set("Local")
            self.label_status.configure(
                text="Você pode criar sistemas locais e gerais."
            )
        else:
            self.segmento_origem.set("Local")
            self.segmento_origem.configure(state="disabled")
            self.label_status.configure(
                text="Você pode criar e editar apenas sistemas locais."
            )

    def _aplicar_permissoes(self, origem):
        if origem == "Geral" and not self.pode_editar_geral:
            self.segmento_origem.configure(state="disabled")
            self.entry_nome.configure(state="disabled")
            self.btn_salvar.configure(state="disabled")
            self.btn_excluir.configure(state="disabled")
            self.label_status.configure(
                text="Sistema geral: somente administradores podem alterar."
            )
            return

        self.entry_nome.configure(state="normal")
        self.btn_salvar.configure(state="normal")
        self.btn_excluir.configure(state="normal")

        if self.pode_editar_geral:
            self.segmento_origem.configure(state="normal")
            self.label_status.configure(
                text=f"Sistema {origem.lower()}: edição liberada."
            )
        else:
            self.segmento_origem.set("Local")
            self.segmento_origem.configure(state="disabled")
            self.label_status.configure(
                text="Sistema local: edição liberada."
            )

    def _salvar(self):
        nome = self.entry_nome.get().strip()
        origem = self.segmento_origem.get().strip() or "Local"

        if not nome:
            messagebox.showerror("Erro", "Preencha o nome do sistema.")
            return

        if origem == "Geral" and not self.pode_editar_geral:
            messagebox.showerror(
                "Erro",
                "Você não tem permissão para alterar sistemas gerais."
            )
            return

        if self.idx_selecionado is not None:
            linha = self.df_sistemas.iloc[self.idx_selecionado]
            nome_atual = str(linha.get("Sistema", "")).strip()
            origem_atual = str(linha.get("Origem", "Local")).strip() or "Local"

            if origem_atual == "Geral" and not self.pode_editar_geral:
                messagebox.showerror(
                    "Erro",
                    "Você não tem permissão para editar sistemas gerais."
                )
                return

            df_teste = self.df_sistemas.drop(self.idx_selecionado).reset_index(drop=True)

            duplicado = (
                (df_teste["Sistema"].fillna("").astype(str).str.strip().str.casefold() == nome.casefold()) &
                (df_teste["Origem"].fillna("").astype(str).str.strip() == origem)
            )

            if duplicado.any():
                messagebox.showwarning(
                    "Aviso",
                    "Já existe um sistema com esse nome nessa origem."
                )
                return

            self.df_sistemas.loc[self.idx_selecionado, "Sistema"] = nome
            self.df_sistemas.loc[self.idx_selecionado, "Origem"] = origem

            ok = salvar_sistemas_por_origem(self.df_sistemas)

            if not ok and origem == "Geral":
                messagebox.showwarning(
                    "Aviso",
                    "Não foi possível salvar os sistemas gerais na pasta de rede."
                )
                return

            self._recarregar()
            self._novo()
            messagebox.showinfo("Sucesso", "Sistema atualizado.")
            return

        ok, mensagem = salvar_sistema(nome, origem)

        if not ok:
            messagebox.showwarning("Aviso", mensagem)
            return

        self._recarregar()
        self._novo()
        messagebox.showinfo("Sucesso", mensagem)

    def _excluir(self):
        if self.idx_selecionado is None:
            messagebox.showwarning("Aviso", "Selecione um sistema para excluir.")
            return

        linha = self.df_sistemas.iloc[self.idx_selecionado]
        nome = str(linha.get("Sistema", "")).strip()
        origem = str(linha.get("Origem", "Local")).strip() or "Local"

        if origem == "Geral" and not self.pode_editar_geral:
            messagebox.showerror(
                "Erro",
                "Você não tem permissão para excluir sistemas gerais."
            )
            return

        confirmar = messagebox.askyesno(
            "Confirmação",
            f"Excluir sistema '{nome}' ({origem})?"
        )
        if not confirmar:
            return

        ok, mensagem = excluir_sistema(nome, origem)

        if not ok:
            messagebox.showwarning("Aviso", mensagem)
            return

        self._recarregar()
        self._novo()
        messagebox.showinfo("Sucesso", mensagem)