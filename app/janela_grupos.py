import customtkinter as ctk
import tkinter as tk
from tkinter import messagebox
import pandas as pd

from dados.repositorio_grupos import (
    carregar_grupos,
    salvar_grupos_por_origem,
)
from dados.repositorio_permissoes import garantir_validacao_admin, usuario_pode_editar_templates_gerais
from dados.caminhos import CAMINHO_GRUPOS_LOCAIS
from utils.janela import posicionar_janela_responsiva


class JanelaGrupos(ctk.CTkToplevel):
    """
    Janela para gerenciar grupos:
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

        self.title("Gerenciar Grupos")
        posicionar_janela_responsiva(self, largura_pct=0.32, altura_pct=0.55)

        self.callback_atualizar = callback_atualizar
        garantir_validacao_admin()
        self.pode_editar_geral = usuario_pode_editar_templates_gerais()
        self.mapa_lista = {}
        self.idx_selecionado = None
        self._feedback_after_id = None

        self._garantir_arquivo()

        self.df_grupos, self.status_grupos = carregar_grupos()

        self._montar_layout()
        self._novo()
        self._carregar_lista()

    def _garantir_arquivo(self):
        if not CAMINHO_GRUPOS_LOCAIS.exists():
            CAMINHO_GRUPOS_LOCAIS.parent.mkdir(parents=True, exist_ok=True)
            df_vazio = pd.DataFrame(columns=["Grupo"])
            df_vazio.to_csv(CAMINHO_GRUPOS_LOCAIS, index=False, encoding="utf-8-sig")

    def _montar_layout(self):
        self.grid_columnconfigure(1, weight=1)
        self.grid_rowconfigure(0, weight=1)

        self.lista = tk.Listbox(self, width=34)
        self.lista.grid(row=0, column=0, sticky="ns", padx=(10, 5), pady=10)
        self.lista.bind("<<ListboxSelect>>", self._ao_selecionar)

        self.painel = ctk.CTkFrame(self)
        self.painel.grid(row=0, column=1, sticky="nsew", padx=(5, 10), pady=10)
        self.painel.grid_columnconfigure(0, weight=1)

        ctk.CTkLabel(
            self.painel,
            text="Nome do Grupo"
        ).grid(row=0, column=0, sticky="w", padx=10, pady=(10, 2))

        self.entry_nome = ctk.CTkEntry(self.painel)
        self.entry_nome.grid(row=1, column=0, sticky="ew", padx=10, pady=(0, 10))

        ctk.CTkLabel(
            self.painel,
            text="Origem"
        ).grid(row=2, column=0, sticky="w", padx=10, pady=(0, 2))

        self.segmento_origem = ctk.CTkSegmentedButton(
            self.painel,
            values=["Local", "Geral"],
            command=self._ao_mudar_origem
        )
        self.segmento_origem.grid(row=3, column=0, sticky="ew", padx=10, pady=(0, 10))
        self.segmento_origem.set("Local")

        self.label_status = ctk.CTkLabel(
            self.painel,
            text="",
            text_color="orange",
            wraplength=500,
            justify="left"
        )
        self.label_status.grid(row=4, column=0, sticky="w", padx=10, pady=(0, 6))

        self.label_feedback = ctk.CTkLabel(
            self.painel,
            text="",
            font=ctk.CTkFont(size=12),
        )
        self.label_feedback.grid(row=5, column=0, sticky="w", padx=10, pady=(0, 8))

        self.frame_botoes = ctk.CTkFrame(self.painel, fg_color="transparent")
        self.frame_botoes.grid(row=6, column=0, sticky="ew", padx=10, pady=10)
        self.frame_botoes.grid_columnconfigure((0, 1, 2), weight=1)

        self.btn_novo = ctk.CTkButton(
            self.frame_botoes,
            text="Novo",
            command=self._novo,
            height=36,
        )
        self.btn_novo.grid(row=0, column=0, sticky="ew", padx=5)

        self.btn_salvar = ctk.CTkButton(
            self.frame_botoes,
            text="Salvar",
            command=self._salvar,
            height=36,
        )
        self.btn_salvar.grid(row=0, column=1, sticky="ew", padx=5)

        self.btn_excluir = ctk.CTkButton(
            self.frame_botoes,
            text="Excluir",
            fg_color="#dc2626",
            hover_color="#b91c1c",
            command=self._excluir,
            height=36,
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

    def _carregar_lista(self):
        self.lista.delete(0, tk.END)
        self.mapa_lista = {}

        origem_selecionada = self.segmento_origem.get().strip() or "Local"

        df = self.df_grupos.copy()

        if "Origem" not in df.columns:
            df["Origem"] = "Local"

        df_filtrado = df[
            df["Origem"].fillna("").astype(str).str.strip() == origem_selecionada
        ].copy()

        for idx_original, row in df_filtrado.iterrows():
            nome = str(row.get("Grupo", "")).strip()
            origem = str(row.get("Origem", "Local")).strip() or "Local"

            if not nome:
                continue

            texto_lista = f"[{origem}] {nome}"
            self.lista.insert(tk.END, texto_lista)
            self.mapa_lista[texto_lista] = idx_original

    def _ao_selecionar(self, event=None):
        selecao = self.lista.curselection()
        if not selecao:
            return

        selecionado = self.lista.get(selecao[0])
        idx = self.mapa_lista.get(selecionado)
        if idx is None:
            return

        self.idx_selecionado = idx
        linha = self.df_grupos.iloc[idx]

        nome = str(linha.get("Grupo", "")).strip()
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

        if self.pode_editar_geral:
            self.segmento_origem.configure(state="normal")
            self.segmento_origem.set("Local")
            self.label_status.configure(text="Você pode criar grupos locais e gerais.")
        else:
            self.segmento_origem.set("Local")
            self.segmento_origem.configure(state="disabled")
            self.label_status.configure(text="Você pode criar e editar apenas grupos locais.")

        self.entry_nome.configure(state="normal")
        self.btn_salvar.configure(state="normal")
        self.btn_excluir.configure(state="normal")

    def _aplicar_permissoes(self, origem):
        if origem == "Geral" and not self.pode_editar_geral:
            self.segmento_origem.configure(state="disabled")
            self.entry_nome.configure(state="disabled")
            self.btn_salvar.configure(state="disabled")
            self.btn_excluir.configure(state="disabled")
            self.label_status.configure(
                text="Grupo geral: somente administradores podem alterar."
            )
        else:
            self.entry_nome.configure(state="normal")
            self.btn_salvar.configure(state="normal")
            self.btn_excluir.configure(state="normal")

            if self.pode_editar_geral:
                self.segmento_origem.configure(state="normal")
                self.label_status.configure(
                    text=f"Grupo {origem.lower()}: edição liberada."
                )
            else:
                self.segmento_origem.set("Local")
                self.segmento_origem.configure(state="disabled")
                self.label_status.configure(
                    text="Grupo local: edição liberada."
                )

    def _salvar(self):
        nome = self.entry_nome.get().strip()
        origem = self.segmento_origem.get().strip()

        if not nome:
            messagebox.showerror("Erro", "Preencha o nome do grupo.")
            return

        if origem == "Geral" and not self.pode_editar_geral:
            messagebox.showerror(
                "Erro",
                "Você não tem permissão para alterar grupos gerais."
            )
            return

        if self.idx_selecionado is not None:
            linha = self.df_grupos.iloc[self.idx_selecionado]
            origem_atual = str(linha.get("Origem", "Local")).strip() or "Local"

            if origem_atual == "Geral" and not self.pode_editar_geral:
                messagebox.showerror(
                    "Erro",
                    "Você não tem permissão para editar grupos gerais."
                )
                return

            self.df_grupos.loc[self.idx_selecionado, "Grupo"] = nome
            self.df_grupos.loc[self.idx_selecionado, "Origem"] = origem
        else:
            mask_duplicado = (
                (self.df_grupos["Grupo"].astype(str).str.strip() == nome) &
                (self.df_grupos["Origem"].astype(str).str.strip() == origem)
            )

            if mask_duplicado.any():
                self._definir_feedback("Já existe um grupo com esse nome nessa origem.", tipo="alerta")
                return

            novo = pd.DataFrame([{
                "Grupo": nome,
                "Origem": origem,
            }])
            self.df_grupos = pd.concat([self.df_grupos, novo], ignore_index=True)

        ok = salvar_grupos_por_origem(self.df_grupos)

        if not ok and origem == "Geral":
            messagebox.showwarning(
                "Aviso",
                "Não foi possível salvar os grupos gerais na pasta de rede."
            )
            return

        self.df_grupos, self.status_grupos = carregar_grupos()
        self._carregar_lista()

        if self.callback_atualizar:
            self.callback_atualizar()

        self._definir_feedback("Grupo salvo com sucesso.", tipo="sucesso")

    def _ao_mudar_origem(self, valor):
        self.idx_selecionado = None

        self.lista.selection_clear(0, tk.END)

        self.entry_nome.configure(state="normal")
        self.entry_nome.delete(0, "end")

        self._carregar_lista()

        if self.pode_editar_geral:
            self.label_status.configure(
                text=f"Modo {valor.lower()} selecionado. Preencha os dados para um novo grupo."
            )
        else:
            self.label_status.configure(
                text="Modo local selecionado. Preencha os dados para um novo grupo."
            )

    def _excluir(self):
        if self.idx_selecionado is None:
            self._definir_feedback("Selecione um grupo para excluir.", tipo="alerta")
            return

        linha = self.df_grupos.iloc[self.idx_selecionado]
        nome = str(linha.get("Grupo", "")).strip()
        origem_atual = str(linha.get("Origem", "Local")).strip() or "Local"

        if origem_atual == "Geral" and not self.pode_editar_geral:
            messagebox.showerror(
                "Erro",
                "Você não pode excluir grupos gerais."
            )
            return

        confirmar = messagebox.askyesno(
            "Confirmação",
            f"⚠️ Excluir '{nome}' ({origem_atual})?\n\nEssa ação não poderá ser desfeita."
        )
        if not confirmar:
            return

        self.df_grupos = self.df_grupos.drop(self.idx_selecionado).reset_index(drop=True)

        ok = salvar_grupos_por_origem(self.df_grupos)

        if not ok and origem_atual == "Geral":
            messagebox.showwarning(
                "Aviso",
                "Não foi possível atualizar os grupos gerais na pasta de rede."
            )
            return

        self.df_grupos, self.status_grupos = carregar_grupos()
        self._novo()
        self._carregar_lista()

        if self.callback_atualizar:
            self.callback_atualizar()

        self._definir_feedback("Grupo excluído com sucesso.", tipo="sucesso")