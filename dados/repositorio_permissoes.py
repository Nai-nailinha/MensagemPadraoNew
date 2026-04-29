import getpass
import os
from pathlib import Path
import customtkinter as ctk
from tkinter import simpledialog

import pandas as pd

from dados.caminhos import (
    CAMINHO_USUARIOS_ADMIN,
    CAMINHO_CACHE_USUARIOS_ADMIN,
)

PASTA_LOCAL = Path(os.getenv("APPDATA")) / "mensagemPadrao_data"
CAMINHO_EMAIL_ADMIN_LOCAL = PASTA_LOCAL / "email_admin_local.txt"

COLUNAS_PERMISSOES = [
    "Usuario",
    "EmailCorporativo",
    "PermissaoTemplatesGerais",
    "PermissaoGruposGerais",
]


def _garantir_csv(caminho):
    if not caminho.exists():
        df = pd.DataFrame(columns=COLUNAS_PERMISSOES)
        df.to_csv(caminho, index=False, encoding="utf-8-sig")


def _carregar_csv(caminho):
    _garantir_csv(caminho)

    encodings = ["utf-8-sig", "utf-8", "cp1252", "latin-1"]
    ultimo_erro = None

    for encoding in encodings:
        try:
            df = pd.read_csv(caminho, encoding=encoding)
            break
        except Exception as e:
            ultimo_erro = e
    else:
        raise ultimo_erro

    for coluna in COLUNAS_PERMISSOES:
        if coluna not in df.columns:
            df[coluna] = ""

    df = df[COLUNAS_PERMISSOES].fillna("")

    for coluna in COLUNAS_PERMISSOES:
        df[coluna] = df[coluna].astype(str).str.strip()

    return df


def carregar_permissoes():
    if CAMINHO_USUARIOS_ADMIN.exists():
        try:
            df = _carregar_csv(CAMINHO_USUARIOS_ADMIN)
            df.to_csv(CAMINHO_CACHE_USUARIOS_ADMIN, index=False, encoding="utf-8-sig")
            return df, "rede"
        except Exception:
            pass

    if CAMINHO_CACHE_USUARIOS_ADMIN.exists():
        df = _carregar_csv(CAMINHO_CACHE_USUARIOS_ADMIN)
        return df, "cache"

    return pd.DataFrame(columns=COLUNAS_PERMISSOES), "vazio"


def salvar_permissoes(df: pd.DataFrame):
    df = df.copy()

    for coluna in COLUNAS_PERMISSOES:
        if coluna not in df.columns:
            df[coluna] = ""

    df = df[COLUNAS_PERMISSOES].fillna("")

    for coluna in COLUNAS_PERMISSOES:
        df[coluna] = df[coluna].astype(str).str.strip()

    # salva cache local primeiro
    df.to_csv(CAMINHO_CACHE_USUARIOS_ADMIN, index=False, encoding="utf-8-sig")

    caminho_temp = CAMINHO_USUARIOS_ADMIN.with_name("usuarios_admin_temp.csv")

    try:
        df.to_csv(caminho_temp, index=False, encoding="utf-8-sig")

        if CAMINHO_USUARIOS_ADMIN.exists():
            CAMINHO_USUARIOS_ADMIN.unlink()

        caminho_temp.rename(CAMINHO_USUARIOS_ADMIN)

    except Exception as e:
        raise PermissionError(
            f"Não foi possível salvar administradores na rede. Detalhe: {e}"
        )


def obter_usuario_logado():
    return getpass.getuser().strip().lower()


def salvar_email_admin_local(email: str):
    PASTA_LOCAL.mkdir(parents=True, exist_ok=True)
    email = str(email).strip().lower()
    CAMINHO_EMAIL_ADMIN_LOCAL.write_text(email, encoding="utf-8")


def obter_email_admin_local():
    if not CAMINHO_EMAIL_ADMIN_LOCAL.exists():
        return ""

    return CAMINHO_EMAIL_ADMIN_LOCAL.read_text(encoding="utf-8").strip().lower()


def limpar_email_admin_local():
    if CAMINHO_EMAIL_ADMIN_LOCAL.exists():
        CAMINHO_EMAIL_ADMIN_LOCAL.unlink()


def _normalizar(valor):
    return str(valor).strip().lower()


def _valor_sim(valor):
    return _normalizar(valor) in {"sim", "s", "true", "1", "x"}


def _obter_registro_usuario_atual(df: pd.DataFrame):
    if df.empty:
        return pd.DataFrame()

    usuario_windows = obter_usuario_logado()
    email_local = obter_email_admin_local()

    df = df.copy()
    df["Usuario"] = df["Usuario"].astype(str).str.strip().str.lower()
    df["EmailCorporativo"] = df["EmailCorporativo"].astype(str).str.strip().str.lower()

    registro_usuario = df[df["Usuario"] == usuario_windows]

    if not registro_usuario.empty:
        return registro_usuario

    if email_local:
        registro_email = df[df["EmailCorporativo"] == email_local]

        if not registro_email.empty:
            return registro_email

    return pd.DataFrame()


def usuario_eh_admin():
    df, _ = carregar_permissoes()
    registro = _obter_registro_usuario_atual(df)
    return not registro.empty


def usuario_pode_editar_templates_gerais():
    df, _ = carregar_permissoes()
    registro = _obter_registro_usuario_atual(df)

    if registro.empty:
        return False

    return _valor_sim(registro.iloc[0]["PermissaoTemplatesGerais"])


def usuario_pode_editar_grupos_gerais():
    df, _ = carregar_permissoes()
    registro = _obter_registro_usuario_atual(df)

    if registro.empty:
        return False

    return _valor_sim(registro.iloc[0]["PermissaoGruposGerais"])

def garantir_validacao_admin():
    if usuario_eh_admin():
        return True

    root_temp = ctk.CTk()
    root_temp.withdraw()

    email = simpledialog.askstring(
        "Validação administrativa",
        "Usuário Windows não reconhecido como administrador.\n\n"
        "Informe seu e-mail corporativo para validação:"
    )

    root_temp.destroy()

    if not email:
        return False

    salvar_email_admin_local(email)

    return usuario_eh_admin()