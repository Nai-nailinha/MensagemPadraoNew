import pandas as pd

from dados.caminhos import (
    CAMINHO_SISTEMAS_TIME,
    CAMINHO_SISTEMAS_LOCAIS,
    CAMINHO_CACHE_SISTEMAS_TIME,
)

# ==========================================================
# COLUNAS PADRÃO
# ==========================================================
COLUNAS_SISTEMAS = ["Sistema"]
COLUNAS_SISTEMAS_COM_ORIGEM = ["Sistema", "Origem"]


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
        "Sistema": "Sistema",
        "Sistemas": "Sistema",
    }

    novas_colunas = []
    for col in df.columns:
        col_limpa = str(col).strip()
        novas_colunas.append(mapa_colunas.get(col_limpa, col_limpa))

    df.columns = novas_colunas

    for coluna in COLUNAS_SISTEMAS:
        if coluna not in df.columns:
            df[coluna] = ""

    df = df[COLUNAS_SISTEMAS].fillna("")

    for coluna in COLUNAS_SISTEMAS:
        df[coluna] = df[coluna].astype(str)

    df["Sistema"] = df["Sistema"].astype(str).str.strip()
    df = df[df["Sistema"] != ""].copy()

    if not df.empty:
        df["_chave"] = df["Sistema"].astype(str).str.strip().str.casefold()
        df = df.drop_duplicates(subset="_chave", keep="first").copy()
        df.drop(columns=["_chave"], inplace=True)

    df = df.sort_values(
        by="Sistema",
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
def _carregar_csv_sistemas(caminho) -> pd.DataFrame:
    """
    Garante existência e carrega um CSV de sistemas.
    """
    _garantir_csv(caminho, COLUNAS_SISTEMAS)
    return _ler_csv_com_fallback(caminho)


# ==========================================================
# CARREGA SISTEMAS GERAIS
# ==========================================================
def carregar_sistemas_time():
    """
    Carrega sistemas gerais.

    Retorna:
        df, status

    status:
        - 'rede'
        - 'cache'
        - 'vazio'
    """
    if _caminho_existe_seguro(CAMINHO_SISTEMAS_TIME):
        try:
            df = _carregar_csv_sistemas(CAMINHO_SISTEMAS_TIME)
            df.to_csv(CAMINHO_CACHE_SISTEMAS_TIME, index=False, encoding="utf-8-sig")
            return df, "rede"
        except Exception as e:
            print(f"Erro ao carregar sistemas gerais da rede: {e}")

    if _caminho_existe_seguro(CAMINHO_CACHE_SISTEMAS_TIME):
        try:
            df = _carregar_csv_sistemas(CAMINHO_CACHE_SISTEMAS_TIME)
            return df, "cache"
        except Exception as e:
            print(f"Erro ao carregar cache de sistemas gerais: {e}")

    df = pd.DataFrame(columns=COLUNAS_SISTEMAS)
    return df, "vazio"


# ==========================================================
# CARREGA SISTEMAS LOCAIS
# ==========================================================
def carregar_sistemas_locais() -> pd.DataFrame:
    """
    Carrega sistemas locais do usuário.
    """
    try:
        df = _carregar_csv_sistemas(CAMINHO_SISTEMAS_LOCAIS)
    except Exception as e:
        print(f"Erro ao carregar sistemas locais: {e}")
        df = pd.DataFrame(columns=COLUNAS_SISTEMAS)

    df["Origem"] = "Local"
    return df


# ==========================================================
# CARREGA TODOS OS SISTEMAS
# ==========================================================
def carregar_sistemas():
    """
    Carrega sistemas gerais + locais e unifica em um único DataFrame.
    Também garante que os arquivos local e cache existam.
    """
    _garantir_csv(CAMINHO_SISTEMAS_LOCAIS, COLUNAS_SISTEMAS)
    _garantir_csv(CAMINHO_CACHE_SISTEMAS_TIME, COLUNAS_SISTEMAS)

    df_geral, status = carregar_sistemas_time()
    df_geral["Origem"] = "Geral"

    df_local = carregar_sistemas_locais()
    df_local["Origem"] = "Local"

    df_final = pd.concat([df_geral, df_local], ignore_index=True)
    df_final = df_final.fillna("")

    for coluna in COLUNAS_SISTEMAS_COM_ORIGEM:
        if coluna not in df_final.columns:
            df_final[coluna] = ""

    df_final = df_final[COLUNAS_SISTEMAS_COM_ORIGEM]

    if not df_final.empty:
        df_final["_chave"] = (
            df_final["Sistema"].astype(str).str.strip().str.casefold()
            + "|"
            + df_final["Origem"].astype(str).str.strip().str.casefold()
        )
        df_final = df_final.drop_duplicates(subset="_chave", keep="first").copy()
        df_final.drop(columns=["_chave"], inplace=True)

        df_final = df_final.sort_values(
            by=["Origem", "Sistema"],
            key=lambda serie: serie.astype(str).str.casefold()
        ).reset_index(drop=True)

    return df_final, status


# ==========================================================
# SALVAR SOMENTE LOCAIS
# ==========================================================
def salvar_sistemas_locais(df: pd.DataFrame) -> None:
    """
    Salva somente os sistemas locais.
    """
    df = df.copy()

    if "Origem" in df.columns:
        df = df[df["Origem"] == "Local"].copy()

    for coluna in COLUNAS_SISTEMAS:
        if coluna not in df.columns:
            df[coluna] = ""

    df = df[COLUNAS_SISTEMAS].fillna("")
    df = _corrigir_colunas(df)
    df.to_csv(CAMINHO_SISTEMAS_LOCAIS, index=False, encoding="utf-8-sig")


# ==========================================================
# SALVAR SOMENTE GERAIS
# ==========================================================
def salvar_sistemas_gerais(df: pd.DataFrame) -> bool:
    """
    Salva somente os sistemas gerais no arquivo da rede
    e também atualiza o cache local.

    Retorna:
        True se conseguiu salvar na rede
        False se falhou
    """
    df = df.copy()

    if "Origem" in df.columns:
        df = df[df["Origem"] == "Geral"].copy()

    for coluna in COLUNAS_SISTEMAS:
        if coluna not in df.columns:
            df[coluna] = ""

    df = df[COLUNAS_SISTEMAS].fillna("")
    df = _corrigir_colunas(df)

    try:
        df.to_csv(CAMINHO_SISTEMAS_TIME, index=False, encoding="utf-8-sig")
        df.to_csv(CAMINHO_CACHE_SISTEMAS_TIME, index=False, encoding="utf-8-sig")
        return True
    except Exception as e:
        print(f"Erro ao salvar sistemas gerais: {e}")
        return False


# ==========================================================
# SALVAR TUDO POR ORIGEM
# ==========================================================
def salvar_sistemas_por_origem(df: pd.DataFrame) -> bool:
    """
    Salva os sistemas separados por origem:
    - Local -> arquivo local do usuário
    - Geral -> arquivo da rede

    Retorna:
        True se tudo que precisava salvar deu certo
        False se a parte dos gerais falhou
    """
    salvar_sistemas_locais(df)
    return salvar_sistemas_gerais(df)


# ==========================================================
# SALVAR UM SISTEMA
# ==========================================================
def salvar_sistema(nome_sistema: str, origem: str) -> tuple[bool, str]:
    """
    Adiciona um sistema novo na origem informada, evitando duplicidade.
    """
    nome_sistema = str(nome_sistema).strip()
    origem = str(origem).strip() or "Local"

    if not nome_sistema:
        return False, "Informe o nome do sistema."

    if origem not in ["Local", "Geral"]:
        return False, "Origem inválida."

    df_sistemas, _status = carregar_sistemas()

    mask = (
        df_sistemas["Sistema"].astype(str).str.strip().str.casefold() == nome_sistema.casefold()
    ) & (
        df_sistemas["Origem"].astype(str).str.strip() == origem
    )

    if mask.any():
        return False, "Esse sistema já existe nessa origem."

    novo = pd.DataFrame([{
        "Sistema": nome_sistema,
        "Origem": origem,
    }])

    df_sistemas = pd.concat([df_sistemas, novo], ignore_index=True)

    ok = salvar_sistemas_por_origem(df_sistemas)

    if not ok and origem == "Geral":
        return False, "Não foi possível salvar o sistema geral na pasta de rede."

    return True, "Sistema salvo com sucesso."


# ==========================================================
# EXCLUIR UM SISTEMA
# ==========================================================
def excluir_sistema(nome_sistema: str, origem: str) -> tuple[bool, str]:
    """
    Exclui um sistema pela combinação nome + origem.
    """
    nome_sistema = str(nome_sistema).strip()
    origem = str(origem).strip() or "Local"

    if not nome_sistema:
        return False, "Informe o sistema."

    df_sistemas, _status = carregar_sistemas()

    mask = (
        df_sistemas["Sistema"].astype(str).str.strip().str.casefold() == nome_sistema.casefold()
    ) & (
        df_sistemas["Origem"].astype(str).str.strip() == origem
    )

    if not mask.any():
        return False, "Sistema não encontrado."

    df_sistemas = df_sistemas[~mask].copy()

    ok = salvar_sistemas_por_origem(df_sistemas)

    if not ok and origem == "Geral":
        return False, "Não foi possível excluir o sistema geral na pasta de rede."

    return True, "Sistema excluído com sucesso."