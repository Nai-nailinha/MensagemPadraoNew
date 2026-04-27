import os
import shutil
import subprocess
from pathlib import Path
from tkinter import Tk, Label
import time

# ================================
# CONFIG
# ================================
CAMINHO_REDE_DEPLOY = Path(r"\\publicocsc\PublicoCSC\SSCTIAS\Mensagem_Padrao\deploy")
EXE_REDE = CAMINHO_REDE_DEPLOY / "MensagemPadrao.exe"
VERSAO_REDE = CAMINHO_REDE_DEPLOY / "versao.txt"

PASTA_LOCAL = Path(os.getenv("APPDATA")) / "mensagemPadrao_app"
PASTA_LOCAL.mkdir(parents=True, exist_ok=True)

EXE_LOCAL = PASTA_LOCAL / "MensagemPadrao.exe"
VERSAO_LOCAL = PASTA_LOCAL / "versao_local.txt"


# ================================
# FUNÇÕES
# ================================
def ler_versao(caminho_arquivo):
    try:
        return caminho_arquivo.read_text(encoding="utf-8").strip()
    except Exception:
        return "0.0.0"


def atualizar_se_necessario():
    versao_rede = ler_versao(VERSAO_REDE)
    versao_local = ler_versao(VERSAO_LOCAL)

    if (not EXE_LOCAL.exists()) or (versao_rede != versao_local):
        shutil.copy2(EXE_REDE, EXE_LOCAL)
        VERSAO_LOCAL.write_text(versao_rede, encoding="utf-8")


def abrir_programa():
    subprocess.Popen([str(EXE_LOCAL)], shell=True)


# ================================
# TELA SIMPLES
# ================================
root = Tk()
root.title("Mensagem Padrão")
root.geometry("260x70")
root.resizable(False, False)

Label(root, text="Verificando atualizações...", font=("Segoe UI", 10)).pack(expand=True)

root.update()

try:
    atualizar_se_necessario()
except Exception:
    pass

time.sleep(1)
root.destroy()

abrir_programa()