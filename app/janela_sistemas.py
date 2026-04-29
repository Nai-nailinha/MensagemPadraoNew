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
    salvar_sistemas_por_origem,
    salvar_sistema,
    excluir_sistema
)

from dados.repositorio_permissoes import garantir_validacao_admin, usuario_pode_editar_templates_gerais
from dados.caminhos import CAMINHO_SISTEMAS_LOCAIS
from utils.janela import posicionar_janela_responsiva
from dados.repositorio_templates import carregar_templates
from dados.repositorio_sistemas import carregar_sistemas

class JanelaSistemas(ctk.CTkToplevel):
    """
    Janela para gerenciar sistemas:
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

        self.title("Gerenciar Sistemas")
        posicionar_janela_responsiva(
            self,
            largura_pct=0.30,
            altura_pct=0.50,
            largura_min=640,
            altura_min=420,
            largura_max=760,
            altura_max=520
        )

        self.callback_atualizar = callback_atualizar
        garantir_validacao_admin()
        self.pode_editar_geral = usuario_pode_editar_templates_gerais()
        self.mapa_lista = {}
        self.idx_selecionado = None

        self._garantir_arquivo()

        self.df_sistemas, self.status_sistemas = carregar_sistemas()

        self._montar_layout()
        self._carregar_lista()
        self._novo()

    def _garantir_arquivo(self):
        if not CAMINHO_SISTEMAS_LOCAIS.exists():
            CAMINHO_SISTEMAS_LOCAIS.parent.mkdir(parents=True, exist_ok=True)
            df_vazio = pd.DataFrame(columns=["Sistema"])
            df_vazio.to_csv(CAMINHO_SISTEMAS_LOCAIS, index=False, encoding="utf-8-sig")

    def _montar_layout(self):
        self.grid_columnconfigure(1, weight=1)
        self.grid_rowconfigure(0, weight=1)

        self.lista = tk.Listbox(self, width=36)
        self.lista.grid(row=0, column=0, sticky="ns", padx=(10, 5), pady=10)
        self.lista.bind("<<ListboxSelect>>", self._ao_selecionar)

        self.painel = ctk.CTkFrame(self)
        self.painel.grid(row=0, column=1, sticky="nsew", padx=(5, 10), pady=10)
        self.painel.grid_columnconfigure(0, weight=1)

        ctk.CTkLabel(
            self.painel,
            text="Nome do Sistema"
        ).grid(row=0, column=0, sticky="w", padx=10, pady=(10, 2))

        self.entry_nome = ctk.CTkEntry(self.painel)
        self.entry_nome.grid(row=1, column=0, sticky="ew", padx=10, pady=(0, 10))

        ctk.CTkLabel(
            self.painel,
            text="Origem"
        ).grid(row=2, column=0, sticky="w", padx=10, pady=(0, 2))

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
            wraplength=500,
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
        self.entry_templates.insert(0, str(linha.get("PermissaoTemplatesGerais", "")).strip() or "Sim")

        self.entry_grupos.delete(0, "end")
        self.entry_grupos.insert(0, str(linha.get("PermissaoGruposGerais", "")).strip() or "Sim")

    def _ao_selecionar(self, event=None):
        selecao = self.lista.curselection()
        if not selecao:
            return

        texto_lista = self.lista.get(selecao[0])
        idx = self.mapa_lista.get(texto_lista)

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
            self.label_status.configure(text="Você pode criar sistemas locais e gerais.")
        else:
            self.segmento_origem.set("Local")
            self.segmento_origem.configure(state="disabled")
            self.label_status.configure(text="Você pode criar e editar apenas sistemas locais.")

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

    def _nome_duplicado(self, nome, ignorar_idx=None):
        nome_normalizado = nome.strip().lower()

        for idx, row in self.df_sistemas.reset_index(drop=True).iterrows():
            if ignorar_idx is not None and idx == ignorar_idx:
                continue

            nome_existente = str(row.get("Sistema", "")).strip().lower()
            if nome_existente == nome_normalizado:
                return True

        return False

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

        # ======================================================
        # EDIÇÃO DE SISTEMA EXISTENTE
        # ======================================================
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

            # evita duplicidade em outra linha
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

            # carrega templates para propagar alteração
            df_templates, _ = carregar_templates()

            mask_templates_vinculados = (
                (df_templates["Sistema"].fillna("").astype(str).str.strip() == nome_atual) &
                (df_templates["Origem"].fillna("").astype(str).str.strip() == origem_atual)
            )

            qtd_vinculados = int(mask_templates_vinculados.sum())

            mudou_nome = nome != nome_atual
            mudou_origem = origem != origem_atual

            if qtd_vinculados > 0 and (mudou_nome or mudou_origem):
                confirmar = messagebox.askyesno(
                    "Confirmação",
                    f"Esse sistema está vinculado a {qtd_vinculados} template(s).\n\n"
                    f"As alterações serão aplicadas a todos eles.\n\n"
                    f"Deseja continuar?"
                )
                if not confirmar:
                    return

                df_templates.loc[mask_templates_vinculados, "Sistema"] = nome
                df_templates.loc[mask_templates_vinculados, "Origem"] = origem

                ok_templates = salvar_templates_por_origem(df_templates)
                if not ok_templates and origem == "Geral":
                    messagebox.showwarning(
                        "Aviso",
                        "Não foi possível salvar os templates gerais na pasta de rede."
                    )
                    return

            # atualiza sistema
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

        # ======================================================
        # NOVO SISTEMA
        # ======================================================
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

        # ======================================================
        # VERIFICA TEMPLATES VINCULADOS
        # ======================================================
        df_templates, _ = carregar_templates()

        mask_templates_vinculados = (
            (df_templates["Sistema"].fillna("").astype(str).str.strip() == nome) &
            (df_templates["Origem"].fillna("").astype(str).str.strip() == origem)
        )

        qtd_vinculados = int(mask_templates_vinculados.sum())

        if qtd_vinculados > 0:
            confirmar = messagebox.askyesno(
                "Confirmação",
                f"Esse sistema está vinculado a {qtd_vinculados} template(s).\n\n"
                f"Caso queira prosseguir, todos os templates vinculados serão excluídos.\n\n"
                f"Deseja continuar?"
            )
            if not confirmar:
                return
        else:
            confirmar = messagebox.askyesno(
                "Confirmação",
                f"Excluir sistema '{nome}' ({origem})?"
            )
            if not confirmar:
                return

        # ======================================================
        # EXCLUI TEMPLATES VINCULADOS PRIMEIRO
        # ======================================================
        if qtd_vinculados > 0:
            df_templates = df_templates.loc[~mask_templates_vinculados].reset_index(drop=True)

            ok_templates = salvar_templates_por_origem(df_templates)
            if not ok_templates and origem == "Geral":
                messagebox.showwarning(
                    "Aviso",
                    "Não foi possível atualizar os templates gerais na pasta de rede."
                )
                return

        # ======================================================
        # EXCLUI O SISTEMA
        # ======================================================
        ok, mensagem = excluir_sistema(nome, origem)

        if not ok:
            messagebox.showwarning("Aviso", mensagem)
            return

        self._recarregar()
        self._novo()

        if qtd_vinculados > 0:
            messagebox.showinfo(
                "Sucesso",
                f"Sistema excluído com sucesso.\n\n"
                f"{qtd_vinculados} template(s) vinculado(s) também foram excluídos."
            )
        else:
            messagebox.showinfo("Sucesso", mensagem)
