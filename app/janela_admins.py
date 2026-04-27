import customtkinter as ctk
from tkinter import messagebox
import pandas as pd

from dados.repositorio_permissoes import (
    carregar_permissoes,
    salvar_permissoes,
    obter_usuario_logado,
    usuario_eh_admin,
)


class JanelaAdmins(ctk.CTkToplevel):
    def __init__(self, master, callback_atualizar=None):
        super().__init__(master)

        self.callback_atualizar = callback_atualizar
        self.title("Gerenciar administradores")
        self.geometry("700x500")
        self.resizable(False, False)

        self.transient(master)
        self.grab_set()

        self.usuario_logado = obter_usuario_logado()

        if not usuario_eh_admin():
            messagebox.showerror(
                "Acesso negado",
                "Somente administradores podem gerenciar permissões."
            )
            self.destroy()
            return

        self.df_admins, _ = carregar_permissoes()

        self.grid_columnconfigure(0, weight=1)
        self.grid_rowconfigure(1, weight=1)

        self._montar_layout()
        self._carregar_lista()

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

        self.lista = ctk.CTkTextbox(corpo)
        self.lista.grid(row=1, column=0, columnspan=3, sticky="nsew", padx=16, pady=(0, 16))

        ctk.CTkLabel(corpo, text="Usuário").grid(row=2, column=0, sticky="w", padx=16, pady=(0, 4))
        self.entry_usuario = ctk.CTkEntry(corpo)
        self.entry_usuario.grid(row=3, column=0, sticky="ew", padx=16, pady=(0, 12))

        ctk.CTkLabel(corpo, text="Pode editar templates gerais? (Sim/Não)").grid(row=4, column=0, sticky="w", padx=16, pady=(0, 4))
        self.entry_templates = ctk.CTkEntry(corpo)
        self.entry_templates.insert(0, "Sim")
        self.entry_templates.grid(row=5, column=0, sticky="ew", padx=16, pady=(0, 12))

        ctk.CTkLabel(corpo, text="Pode editar grupos gerais? (Sim/Não)").grid(row=6, column=0, sticky="w", padx=16, pady=(0, 4))
        self.entry_grupos = ctk.CTkEntry(corpo)
        self.entry_grupos.insert(0, "Sim")
        self.entry_grupos.grid(row=7, column=0, sticky="ew", padx=16, pady=(0, 12))

        self.botao_adicionar = ctk.CTkButton(
            corpo,
            text="Adicionar / atualizar admin",
            command=self._adicionar_ou_atualizar,
        )
        self.botao_adicionar.grid(row=8, column=0, sticky="ew", padx=16, pady=(0, 8))

        self.botao_remover = ctk.CTkButton(
            corpo,
            text="Remover admin",
            command=self._remover,
            fg_color="#b91c1c",
            hover_color="#991b1b",
        )
        self.botao_remover.grid(row=9, column=0, sticky="ew", padx=16, pady=(0, 16))

    def _carregar_lista(self):
        self.lista.configure(state="normal")
        self.lista.delete("1.0", "end")

        if self.df_admins.empty:
            self.lista.insert("1.0", "Nenhum administrador cadastrado.")
        else:
            linhas = []
            for _, row in self.df_admins.iterrows():
                linhas.append(
                    f"Usuário: {row['Usuario']} | Templates Gerais: {row['PermissaoTemplatesGerais']} | "
                    f"Grupos Gerais: {row['PermissaoGruposGerais']}"
                )
            self.lista.insert("1.0", "\n".join(linhas))

        self.lista.configure(state="disabled")

    def _adicionar_ou_atualizar(self):
        usuario = self.entry_usuario.get().strip().lower()
        pode_templates = self.entry_templates.get().strip() or "Não"
        pode_grupos = self.entry_grupos.get().strip() or "Não"

        if not usuario:
            messagebox.showerror("Erro", "Informe o usuário.")
            return

        df = self.df_admins.copy()

        if "Usuario" not in df.columns:
            df = pd.DataFrame(columns=[
                "Usuario",
                "PermissaoTemplatesGerais",
                "PermissaoGruposGerais",
            ])

        mask = df["Usuario"].astype(str).str.strip().str.lower() == usuario if not df.empty else pd.Series(dtype=bool)

        if not df.empty and mask.any():
            idx = df[mask].index[0]
            df.loc[idx, "PermissaoTemplatesGerais"] = pode_templates
            df.loc[idx, "PermissaoGruposGerais"] = pode_grupos
        else:
            nova_linha = pd.DataFrame([{
                "Usuario": usuario,
                "PermissaoTemplatesGerais": pode_templates,
                "PermissaoGruposGerais": pode_grupos,
            }])
            df = pd.concat([df, nova_linha], ignore_index=True)

        salvar_permissoes(df)
        self.df_admins = df
        self._carregar_lista()
        self.entry_usuario.delete(0, "end")
        messagebox.showinfo("Sucesso", "Permissões salvas com sucesso.")

        if self.callback_atualizar:
            self.callback_atualizar()

    def _remover(self):
        usuario = self.entry_usuario.get().strip().lower()

        if not usuario:
            messagebox.showerror("Erro", "Informe o usuário para remover.")
            return

        if usuario == self.usuario_logado:
            messagebox.showerror("Erro", "Você não pode remover seu próprio acesso por aqui.")
            return

        df = self.df_admins.copy()

        if df.empty:
            messagebox.showerror("Erro", "Não há administradores cadastrados.")
            return

        mask = df["Usuario"].astype(str).str.strip().str.lower() == usuario
        if not mask.any():
            messagebox.showerror("Erro", "Usuário não encontrado.")
            return

        df = df[~mask].copy()
        salvar_permissoes(df)
        self.df_admins = df
        self._carregar_lista()
        self.entry_usuario.delete(0, "end")
        messagebox.showinfo("Sucesso", "Administrador removido com sucesso.")

        if self.callback_atualizar:
            self.callback_atualizar()