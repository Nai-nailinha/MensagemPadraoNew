import customtkinter as ctk
import tkinter as tk
from tkinter import messagebox
import pandas as pd

from dados.repositorio_permissoes import (
    carregar_permissoes,
    salvar_permissoes,
    obter_usuario_logado,
    garantir_validacao_admin,
)


COLUNAS_PERMISSOES = [
    "Usuario",
    "EmailCorporativo",
    "PermissaoTemplatesGerais",
    "PermissaoGruposGerais",
]


class JanelaAdmins(ctk.CTkToplevel):
    def __init__(self, master, callback_atualizar=None):
        super().__init__(master)

        self.callback_atualizar = callback_atualizar
        self.title("Gerenciar administradores")
        self.geometry("760x580")
        self.resizable(False, False)

        self.transient(master)
        self.grab_set()

        self.usuario_logado = obter_usuario_logado()

        if not garantir_validacao_admin():
            messagebox.showerror(
                "Acesso negado",
                "Somente administradores podem gerenciar permissões."
            )
            self.destroy()
            return

        self.df_admins, _ = carregar_permissoes()
        self.df_admins = self._normalizar_dataframe(self.df_admins)

        self.grid_columnconfigure(0, weight=1)
        self.grid_rowconfigure(1, weight=1)

        self.mapa_lista = {}
        self._montar_layout()
        self._carregar_lista()

    def _normalizar_dataframe(self, df):
        df = df.copy()

        for coluna in COLUNAS_PERMISSOES:
            if coluna not in df.columns:
                df[coluna] = ""

        df = df[COLUNAS_PERMISSOES].fillna("")

        for coluna in COLUNAS_PERMISSOES:
            df[coluna] = df[coluna].astype(str).str.strip()

        return df

    def _montar_layout(self):
        topo = ctk.CTkFrame(self, corner_radius=12)
        topo.grid(row=0, column=0, sticky="ew", padx=16, pady=(16, 8))
        topo.grid_columnconfigure(0, weight=1)

        titulo = ctk.CTkLabel(
            topo,
            text="Administradores",
            font=ctk.CTkFont(size=20, weight="bold"),
        )
        titulo.grid(row=0, column=0, sticky="w", padx=16, pady=(12, 2))

        subtitulo = ctk.CTkLabel(
            topo,
            text=f"Usuário atual: {self.usuario_logado}",
            font=ctk.CTkFont(size=13),
        )
        subtitulo.grid(row=1, column=0, sticky="w", padx=16, pady=(0, 12))

        corpo = ctk.CTkFrame(self, corner_radius=12)
        corpo.grid(row=1, column=0, sticky="nsew", padx=16, pady=8)
        corpo.grid_columnconfigure(0, weight=1)
        corpo.grid_rowconfigure(1, weight=1)

        self.lista = tk.Listbox(corpo, height=8)
        self.lista.grid(row=1, column=0, sticky="nsew", padx=16, pady=(0, 16))
        self.lista.bind("<<ListboxSelect>>", self._ao_selecionar)

        ctk.CTkLabel(corpo, text="Usuário Windows").grid(
            row=2, column=0, sticky="w", padx=16, pady=(0, 4)
        )
        self.entry_usuario = ctk.CTkEntry(corpo)
        self.entry_usuario.grid(row=3, column=0, sticky="ew", padx=16, pady=(0, 10))

        ctk.CTkLabel(corpo, text="E-mail corporativo").grid(
            row=4, column=0, sticky="w", padx=16, pady=(0, 4)
        )
        self.entry_email = ctk.CTkEntry(corpo)
        self.entry_email.grid(row=5, column=0, sticky="ew", padx=16, pady=(0, 10))

        ctk.CTkLabel(corpo, text="Pode editar templates gerais? (Sim/Não)").grid(
            row=6, column=0, sticky="w", padx=16, pady=(0, 4)
        )
        self.entry_templates = ctk.CTkEntry(corpo)
        self.entry_templates.insert(0, "Sim")
        self.entry_templates.grid(row=7, column=0, sticky="ew", padx=16, pady=(0, 10))

        ctk.CTkLabel(corpo, text="Pode editar grupos gerais? (Sim/Não)").grid(
            row=8, column=0, sticky="w", padx=16, pady=(0, 4)
        )
        self.entry_grupos = ctk.CTkEntry(corpo)
        self.entry_grupos.insert(0, "Sim")
        self.entry_grupos.grid(row=9, column=0, sticky="ew", padx=16, pady=(0, 12))

        self.botao_adicionar = ctk.CTkButton(
            corpo,
            text="Adicionar / atualizar admin",
            command=self._adicionar_ou_atualizar,
        )
        self.botao_adicionar.grid(row=10, column=0, sticky="ew", padx=16, pady=(0, 8))

        self.botao_remover = ctk.CTkButton(
            corpo,
            text="Remover admin",
            command=self._remover,
            fg_color="#b91c1c",
            hover_color="#991b1b",
        )
        self.botao_remover.grid(row=11, column=0, sticky="ew", padx=16, pady=(0, 16))

    def _carregar_lista(self):
        self.lista.delete(0, tk.END)
        self.mapa_lista = {}

        if self.df_admins.empty:
            self.lista.insert(tk.END, "Nenhum administrador cadastrado.")
            return

        for idx, row in self.df_admins.reset_index(drop=True).iterrows():
            usuario = str(row.get("Usuario", "")).strip()
            email = str(row.get("EmailCorporativo", "")).strip()
            templates = str(row.get("PermissaoTemplatesGerais", "")).strip()
            grupos = str(row.get("PermissaoGruposGerais", "")).strip()

            texto = (
                f"Usuário: {usuario or '-'} | "
                f"E-mail: {email or '-'} | "
                f"Templates: {templates or '-'} | "
                f"Grupos: {grupos or '-'}"
            )

            self.lista.insert(tk.END, texto)
            self.mapa_lista[texto] = idx

    def _ao_selecionar(self, event=None):
        selecao = self.lista.curselection()

        if not selecao:
            return

        texto_lista = self.lista.get(selecao[0])
        idx = self.mapa_lista.get(texto_lista)

        if idx is None:
            return

        linha = self.df_admins.reset_index(drop=True).iloc[idx]

        self.entry_usuario.delete(0, "end")
        self.entry_usuario.insert(0, str(linha.get("Usuario", "")).strip())

        self.entry_email.delete(0, "end")
        self.entry_email.insert(0, str(linha.get("EmailCorporativo", "")).strip())

        self.entry_templates.delete(0, "end")
        self.entry_templates.insert(
            0,
            str(linha.get("PermissaoTemplatesGerais", "")).strip() or "Sim"
        )

        self.entry_grupos.delete(0, "end")
        self.entry_grupos.insert(
            0,
            str(linha.get("PermissaoGruposGerais", "")).strip() or "Sim"
        )            

    def _adicionar_ou_atualizar(self):
        usuario = self.entry_usuario.get().strip().lower()
        email = self.entry_email.get().strip().lower()
        pode_templates = self.entry_templates.get().strip() or "Não"
        pode_grupos = self.entry_grupos.get().strip() or "Não"

        if not usuario and not email:
            messagebox.showerror(
                "Erro",
                "Informe o usuário Windows ou o e-mail corporativo."
            )
            return

        df = self._normalizar_dataframe(self.df_admins)

        df["Usuario"] = df["Usuario"].astype(str).str.strip().str.lower()
        df["EmailCorporativo"] = df["EmailCorporativo"].astype(str).str.strip().str.lower()

        mask = (
            ((df["Usuario"] == usuario) & (usuario != "")) |
            ((df["EmailCorporativo"] == email) & (email != ""))
        )

        if not df.empty and mask.any():
            idx = df[mask].index[0]

            df.loc[idx, "Usuario"] = usuario
            df.loc[idx, "EmailCorporativo"] = email
            df.loc[idx, "PermissaoTemplatesGerais"] = pode_templates
            df.loc[idx, "PermissaoGruposGerais"] = pode_grupos
        else:
            nova_linha = pd.DataFrame([{
                "Usuario": usuario,
                "EmailCorporativo": email,
                "PermissaoTemplatesGerais": pode_templates,
                "PermissaoGruposGerais": pode_grupos,
            }])

            df = pd.concat([df, nova_linha], ignore_index=True)

        salvar_permissoes(df)
        self.df_admins = self._normalizar_dataframe(df)
        self._carregar_lista()
        self._limpar_campos()

        messagebox.showinfo("Sucesso", "Permissões salvas com sucesso.")

        if self.callback_atualizar:
            self.callback_atualizar()

    def _remover(self):
        usuario = self.entry_usuario.get().strip().lower()
        email = self.entry_email.get().strip().lower()

        if not usuario and not email:
            messagebox.showerror(
                "Erro",
                "Informe o usuário Windows ou o e-mail corporativo para remover."
            )
            return

        if usuario and usuario == self.usuario_logado:
            messagebox.showerror(
                "Erro",
                "Você não pode remover seu próprio acesso por aqui."
            )
            return

        df = self._normalizar_dataframe(self.df_admins)

        if df.empty:
            messagebox.showerror("Erro", "Não há administradores cadastrados.")
            return

        df["Usuario"] = df["Usuario"].astype(str).str.strip().str.lower()
        df["EmailCorporativo"] = df["EmailCorporativo"].astype(str).str.strip().str.lower()

        mask = (
            ((df["Usuario"] == usuario) & (usuario != "")) |
            ((df["EmailCorporativo"] == email) & (email != ""))
        )

        if not mask.any():
            messagebox.showerror("Erro", "Administrador não encontrado.")
            return

        df = df[~mask].copy()

        salvar_permissoes(df)
        self.df_admins = self._normalizar_dataframe(df)
        self._carregar_lista()
        self._limpar_campos()

        messagebox.showinfo("Sucesso", "Administrador removido com sucesso.")

        if self.callback_atualizar:
            self.callback_atualizar()

    def _limpar_campos(self):
        self.entry_usuario.delete(0, "end")
        self.entry_email.delete(0, "end")