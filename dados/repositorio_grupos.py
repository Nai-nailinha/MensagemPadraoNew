import pandas as pd

from dados.caminhos import (
    CAMINHO_GRUPOS_TIME,
    CAMINHO_GRUPOS_LOCAIS,
    CAMINHO_CACHE_GRUPOS_TIME,
)

# ==========================================================
# COLUNAS PADRÃO
# ==========================================================
COLUNAS_GRUPOS = ["Grupo"]
COLUNAS_GRUPOS_COM_ORIGEM = ["Grupo", "Origem"]


# ==========================================================
# GARANTE CSV
# ==========================================================
def _garantir_csv(caminho, colunas):
    """
    Cria um CSV vazio se ele não existir.
    """
    if not caminho.exists():
        caminho.parent.mkdir(parents=True, exist_ok=True)
        df = pd.DataFrame(columns=colunas)
        df.to_csv(caminho, index=False, encoding="utf-8-sig")


# ==========================================================
# EXISTE COM SEGURANÇA
# ==========================================================
def _caminho_existe_seguro(caminho) -> bool:
    """
    Verifica se o caminho existe sem derrubar o app
    em caso de falha de rede.
    """
    try:
        return caminho.exists()
    except Exception as e:
        print(f"Erro ao acessar caminho {caminho}: {e}")
        return False


# ==========================================================
# PADRONIZA COLUNAS
# ==========================================================
def _corrigir_colunas(df: pd.DataFrame) -> pd.DataFrame:
    """
    Garante que o DataFrame tenha as colunas mínimas esperadas,
    inclusive tratando variações comuns de nome.
    """
    mapa_colunas = {
        "Grupo": "Grupo",
        "Grupos": "Grupo",
    }

    novas_colunas = []
    for col in df.columns:
        col_limpa = str(col).strip()
        novas_colunas.append(mapa_colunas.get(col_limpa, col_limpa))

    df.columns = novas_colunas

    for coluna in COLUNAS_GRUPOS:
        if coluna not in df.columns:
            df[coluna] = ""

    df = df[COLUNAS_GRUPOS].fillna("")

    for coluna in COLUNAS_GRUPOS:
        df[coluna] = df[coluna].astype(str)

    df["Grupo"] = df["Grupo"].astype(str).str.strip()
    df = df[df["Grupo"] != ""].copy()

    if not df.empty:
        df["_chave"] = df["Grupo"].astype(str).str.strip().str.casefold()
        df = df.drop_duplicates(subset="_chave", keep="first").copy()
        df.drop(columns=["_chave"], inplace=True)

    df = df.sort_values(
        by="Grupo",
        key=lambda serie: serie.astype(str).str.casefold()
    ).reset_index(drop=True)

    return df


# ==========================================================
# LEITURA COM FALLBACK DE ENCODING
# ==========================================================
def _ler_csv_com_fallback(caminho) -> pd.DataFrame:
    """
    Tenta ler o CSV usando alguns encodings comuns.
    """
    encodings = ["utf-8-sig", "utf-8", "cp1252", "latin-1"]
    ultimo_erro = None

    for encoding in encodings:
        try:
            df = pd.read_csv(
                caminho,
                encoding=encoding,
                sep=",",
                quotechar='"',
                engine="python",
                keep_default_na=False,
            )
            return _corrigir_colunas(df)
        except Exception as e:
            ultimo_erro = e

    raise ultimo_erro


# ==========================================================
# CARREGAMENTO BASE
# ==========================================================
def _carregar_csv_grupos(caminho) -> pd.DataFrame:
    """
    Garante existência e carrega um CSV de grupos.
    """
    _garantir_csv(caminho, COLUNAS_GRUPOS)
    return _ler_csv_com_fallback(caminho)


# ==========================================================
# CARREGA GRUPOS GERAIS
# ==========================================================
def carregar_grupos_time():
    """
    Carrega grupos gerais.

    Retorna:
        df, status

    status:
        - 'rede'
        - 'cache'
        - 'vazio'
    """
    if _caminho_existe_seguro(CAMINHO_GRUPOS_TIME):
        try:
            df = _carregar_csv_grupos(CAMINHO_GRUPOS_TIME)
            df.to_csv(CAMINHO_CACHE_GRUPOS_TIME, index=False, encoding="utf-8-sig")
            return df, "rede"
        except Exception as e:
            print(f"Erro ao carregar grupos gerais da rede: {e}")

    if _caminho_existe_seguro(CAMINHO_CACHE_GRUPOS_TIME):
        try:
            df = _carregar_csv_grupos(CAMINHO_CACHE_GRUPOS_TIME)
            return df, "cache"
        except Exception as e:
            print(f"Erro ao carregar cache de grupos gerais: {e}")

    df = pd.DataFrame(columns=COLUNAS_GRUPOS)
    return df, "vazio"


# ==========================================================
# CARREGA GRUPOS LOCAIS
# ==========================================================
def carregar_grupos_locais() -> pd.DataFrame:
    """
    Carrega grupos locais do usuário.
    """
    try:
        df = _carregar_csv_grupos(CAMINHO_GRUPOS_LOCAIS)
    except Exception as e:
        print(f"Erro ao carregar grupos locais: {e}")
        df = pd.DataFrame(columns=COLUNAS_GRUPOS)

    df["Origem"] = "Local"
    return df


# ==========================================================
# CARREGA TODOS OS GRUPOS
# ==========================================================
def carregar_grupos():
    """
    Carrega grupos gerais + locais e unifica em um único DataFrame.
    Também garante que os arquivos local e cache existam.
    """
    _garantir_csv(CAMINHO_GRUPOS_LOCAIS, COLUNAS_GRUPOS)
    _garantir_csv(CAMINHO_CACHE_GRUPOS_TIME, COLUNAS_GRUPOS)

    df_geral, status = carregar_grupos_time()
    df_geral["Origem"] = "Geral"

    df_local = carregar_grupos_locais()
    df_local["Origem"] = "Local"

    df_final = pd.concat([df_geral, df_local], ignore_index=True)
    df_final = df_final.fillna("")

    for coluna in COLUNAS_GRUPOS_COM_ORIGEM:
        if coluna not in df_final.columns:
            df_final[coluna] = ""

    df_final = df_final[COLUNAS_GRUPOS_COM_ORIGEM]

    if not df_final.empty:
        df_final["_chave"] = (
            df_final["Grupo"].astype(str).str.strip().str.casefold()
            + "|"
            + df_final["Origem"].astype(str).str.strip().str.casefold()
        )
        df_final = df_final.drop_duplicates(subset="_chave", keep="first").copy()
        df_final.drop(columns=["_chave"], inplace=True)

        df_final = df_final.sort_values(
            by=["Origem", "Grupo"],
            key=lambda serie: serie.astype(str).str.casefold()
        ).reset_index(drop=True)

    return df_final, status


# ==========================================================
# SALVAR SOMENTE LOCAIS
# ==========================================================
def salvar_grupos_locais(df: pd.DataFrame) -> None:
    """
    Salva somente os grupos locais.
    """
    df = df.copy()

    if "Origem" in df.columns:
        df = df[df["Origem"] == "Local"].copy()

    for coluna in COLUNAS_GRUPOS:
        if coluna not in df.columns:
            df[coluna] = ""

    df = df[COLUNAS_GRUPOS].fillna("")
    df = _corrigir_colunas(df)
    df.to_csv(CAMINHO_GRUPOS_LOCAIS, index=False, encoding="utf-8-sig")


# ==========================================================
# SALVAR SOMENTE GERAIS
# ==========================================================
def salvar_grupos_gerais(df: pd.DataFrame) -> bool:
    """
    Salva somente os grupos gerais no arquivo da rede
    e também atualiza o cache local.

    Retorna:
        True se conseguiu salvar na rede
        False se falhou
    """
    df = df.copy()

    if "Origem" in df.columns:
        df = df[df["Origem"] == "Geral"].copy()

    for coluna in COLUNAS_GRUPOS:
        if coluna not in df.columns:
            df[coluna] = ""

    df = df[COLUNAS_GRUPOS].fillna("")
    df = _corrigir_colunas(df)

    try:
        df.to_csv(CAMINHO_GRUPOS_TIME, index=False, encoding="utf-8-sig")
        df.to_csv(CAMINHO_CACHE_GRUPOS_TIME, index=False, encoding="utf-8-sig")
        return True
    except Exception as e:
        print(f"Erro ao salvar grupos gerais: {e}")
        return False


# ==========================================================
# SALVAR TUDO POR ORIGEM
# ==========================================================
def salvar_grupos_por_origem(df: pd.DataFrame) -> bool:
    """
    Salva os grupos separados por origem:
    - Local -> arquivo local do usuário
    - Geral -> arquivo da rede

    Retorna:
        True se tudo que precisava salvar deu certo
        False se a parte dos gerais falhou
    """
    salvar_grupos_locais(df)
    return salvar_grupos_gerais(df)