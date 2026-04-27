import json
from pathlib import Path

CAMINHO_JANELA = Path("dados_usuario/janela_config.json")

def salvar_posicao_janela(janela):
    try:
        geometria = janela.geometry()
        CAMINHO_JANELA.parent.mkdir(exist_ok=True)

        with open(CAMINHO_JANELA, "w", encoding="utf-8") as f:
            json.dump({"geometry": geometria}, f)
    except Exception:
        pass


def restaurar_posicao_janela(janela):
    try:
        if CAMINHO_JANELA.exists():
            with open(CAMINHO_JANELA, "r", encoding="utf-8") as f:
                data = json.load(f)

            janela.geometry(data.get("geometry", ""))
            return True
    except Exception:
        pass

    return False

def posicionar_janela_responsiva(
    janela,
    largura_pct=0.42,
    altura_pct=0.82,
    largura_min=760,
    altura_min=680,
    largura_max=980,
    altura_max=920,
    margem_direita=30
):
    janela.update_idletasks()

    largura_tela = janela.winfo_screenwidth()
    altura_tela = janela.winfo_screenheight()

    largura = int(largura_tela * largura_pct)
    altura = int(altura_tela * altura_pct)

    largura = max(largura_min, min(largura, largura_max))
    altura = max(altura_min, min(altura, altura_max))

    x = largura_tela - largura - margem_direita
    y = max(20, (altura_tela // 2) - (altura // 2))

    janela.geometry(f"{largura}x{altura}+{x}+{y}")
    janela.minsize(largura_min, altura_min)