import os
import filecmp
import shutil
import subprocess
import threading
from pathlib import Path
from tkinter import Tk, Label, messagebox

CAMINHO_REDE_DEPLOY = Path(r"\\publicocsc\PublicoCSC\SSCTIAS\Mensagem_Padrao\deploy")

PASTA_APP_REDE = CAMINHO_REDE_DEPLOY / "MensagemPadrao"
VERSAO_REDE = CAMINHO_REDE_DEPLOY / "versao.txt"

PASTA_BASE_LOCAL = Path(os.getenv("APPDATA")) / "mensagemPadrao_app"
PASTA_APP_LOCAL = PASTA_BASE_LOCAL / "MensagemPadrao"
VERSAO_LOCAL = PASTA_BASE_LOCAL / "versao_local.txt"

EXE_LOCAL = PASTA_APP_LOCAL / "MensagemPadrao.exe"


def ler_versao(caminho):
    try:
        return caminho.read_text(encoding="utf-8").strip()
    except Exception:
        return "0.0.0"


def arquivos_diferentes(origem, destino):
    if not destino.exists():
        return True

    try:
        if origem.stat().st_size != destino.stat().st_size:
            return True

        return not filecmp.cmp(origem, destino, shallow=False)
    except Exception:
        return True


def sincronizar_pasta(origem, destino):
    destino.mkdir(parents=True, exist_ok=True)

    for item_origem in origem.rglob("*"):
        caminho_relativo = item_origem.relative_to(origem)
        item_destino = destino / caminho_relativo

        if item_origem.is_dir():
            item_destino.mkdir(parents=True, exist_ok=True)
            continue

        item_destino.parent.mkdir(parents=True, exist_ok=True)

        if arquivos_diferentes(item_origem, item_destino):
            shutil.copy2(item_origem, item_destino)

    # remove arquivos locais que não existem mais na rede
    for item_destino in sorted(destino.rglob("*"), reverse=True):
        caminho_relativo = item_destino.relative_to(destino)
        item_origem = origem / caminho_relativo

        if not item_origem.exists():
            if item_destino.is_file():
                item_destino.unlink(missing_ok=True)
            elif item_destino.is_dir():
                try:
                    item_destino.rmdir()
                except OSError:
                    pass


def atualizar_se_necessario():
    if not PASTA_APP_REDE.exists():
        return

    label.config(text="Verificando versão na rede...")
    root.update()

    versao_rede = ler_versao(VERSAO_REDE)
    versao_local = ler_versao(VERSAO_LOCAL)

    if (not EXE_LOCAL.exists()) or (versao_rede != versao_local):
        label.config(text="Atualizando arquivos alterados...\nAguarde um instante.")
        root.update()

        sincronizar_pasta(PASTA_APP_REDE, PASTA_APP_LOCAL)
        VERSAO_LOCAL.write_text(versao_rede, encoding="utf-8")


def abrir_programa():
    if EXE_LOCAL.exists():
        subprocess.Popen([str(EXE_LOCAL)], cwd=str(PASTA_APP_LOCAL), shell=False)
        return True
    return False


def finalizar():
    root.destroy()


def executar_atualizacao():
    try:
        atualizar_se_necessario()

        label.config(text="Abrindo Mensagem Padrão...")
        root.update()

        root.after(600, lambda: (abrir_programa(), finalizar()))

    except Exception as e:
        if EXE_LOCAL.exists():
            label.config(text="Rede indisponível.\nAbrindo versão local...")
            root.update()
            root.after(1000, lambda: (abrir_programa(), finalizar()))
        else:
            messagebox.showerror(
                "Erro",
                f"Não foi possível atualizar ou abrir o sistema.\n\n{e}"
            )
            finalizar()


root = Tk()
root.title("Mensagem Padrão")
root.geometry("360x100")
root.resizable(False, False)

label = Label(root, text="Iniciando...", font=("Segoe UI", 10), justify="center")
label.pack(expand=True)

threading.Thread(target=executar_atualizacao, daemon=True).start()

root.mainloop()