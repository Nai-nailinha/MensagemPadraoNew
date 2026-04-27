from pathlib import Path
import os
import sys

# ==========================================================
# Diretório base do projeto
# ==========================================================
BASE_DIR = Path(__file__).resolve().parent.parent

# ==========================================================
# Pasta de rede - arquivos GERAIS
# ==========================================================
CAMINHO_REDE = Path(r"\\publicocsc\PublicoCSC\SSCTIAS\Mensagem_Padrao\templates")

CAMINHO_TEMPLATES_TIME = CAMINHO_REDE / "templates_time.csv"
CAMINHO_GRUPOS_TIME = CAMINHO_REDE / "grupos_time.csv"
CAMINHO_USUARIOS_ADMIN = CAMINHO_REDE / "usuarios_admin.csv"
CAMINHO_SISTEMAS_TIME = CAMINHO_REDE / "sistemas_time.csv"

# ==========================================================
# Dados locais do usuário - AppData\Roaming
# ==========================================================
APPDATA_ROAMING = Path(os.getenv("APPDATA")) / "mensagemPadrao_data"
APPDATA_ROAMING.mkdir(parents=True, exist_ok=True)

CAMINHO_TEMPLATES_LOCAIS = APPDATA_ROAMING / "templates_locais.csv"
CAMINHO_GRUPOS_LOCAIS = APPDATA_ROAMING / "grupos_locais.csv"
CAMINHO_SISTEMAS_LOCAIS = APPDATA_ROAMING / "sistemas_locais.csv"

# ==========================================================
# Cache local - AppData\Local
# ==========================================================
APPDATA_LOCAL = Path(os.getenv("LOCALAPPDATA")) / "mensagemPadrao_data" / "cache"
APPDATA_LOCAL.mkdir(parents=True, exist_ok=True)

CAMINHO_CACHE_TEMPLATES_TIME = APPDATA_LOCAL / "templates_time_cache.csv"
CAMINHO_CACHE_GRUPOS_TIME = APPDATA_LOCAL / "grupos_time_cache.csv"
CAMINHO_CACHE_USUARIOS_ADMIN = APPDATA_LOCAL / "usuarios_admin_cache.csv"
CAMINHO_CACHE_SISTEMAS_TIME = APPDATA_LOCAL / "sistemas_time_cache.csv"

# ==========================================================
# Outros arquivos
# ==========================================================
# ==========================================================
# Recursos do app
# Funciona tanto rodando pelo Python quanto pelo .exe PyInstaller
# ==========================================================
def caminho_recurso(caminho_relativo: str) -> Path:
    if hasattr(sys, "_MEIPASS"):
        return Path(sys._MEIPASS) / caminho_relativo

    return BASE_DIR / caminho_relativo


CAMINHO_ICONE = caminho_recurso("assets/icone_mensagempadrao_axia.ico")
CAMINHO_LOGO_AXIA = caminho_recurso("assets/logo_axia.png")