import getpass
import pandas as pd

from dados.caminhos import (
    CAMINHO_USUARIOS_ADMIN,
    CAMINHO_CACHE_USUARIOS_ADMIN,
)

COLUNAS_PERMISSOES = [
    "Usuario",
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
    df.to_csv(CAMINHO_USUARIOS_ADMIN, index=False, encoding="utf-8-sig")
    df.to_csv(CAMINHO_CACHE_USUARIOS_ADMIN, index=False, encoding="utf-8-sig")


def obter_usuario_logado():
    return getpass.getuser().strip().lower()


def usuario_eh_admin():
    df, _ = carregar_permissoes()
    usuario = obter_usuario_logado()

    if df.empty:
        return False

    usuarios = df["Usuario"].astype(str).str.strip().str.lower()
    return usuario in set(usuarios)


def usuario_pode_editar_templates_gerais():
    df, _ = carregar_permissoes()
    usuario = obter_usuario_logado()

    if df.empty:
        return False

    df["Usuario"] = df["Usuario"].astype(str).str.strip().str.lower()
    registro = df[df["Usuario"] == usuario]

    if registro.empty:
        return False

    valor = str(registro.iloc[0]["PermissaoTemplatesGerais"]).strip().lower()
    return valor in {"sim", "s", "true", "1"}


def usuario_pode_editar_grupos_gerais():
    df, _ = carregar_permissoes()
    usuario = obter_usuario_logado()

    if df.empty:
        return False

    df["Usuario"] = df["Usuario"].astype(str).str.strip().str.lower()
    registro = df[df["Usuario"] == usuario]

    if registro.empty:
        return False

    valor = str(registro.iloc[0]["PermissaoGruposGerais"]).strip().lower()
    return valor in {"sim", "s", "true", "1"}