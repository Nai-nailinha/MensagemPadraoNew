from dataclasses import dataclass, field
from typing import Dict, List
import pandas as pd


# Placeholders suportados no sistema
PLACEHOLDERS = [
    "[CLIENTE]",
    "[INFORMACAO]",
    "[INFORMACAO2]",
    "[INFORMACAO3]",
    "[GRUPO]",
    "[STATUS]",
    "[RESPONSAVEL]",
]


@dataclass
class ResultadoGeracao:
    sucesso: bool
    mensagem: str = ""
    campos_faltantes: List[str] = field(default_factory=list)
    erro: str = ""


def _normalizar_obrigatorios(valor: str) -> List[str]:
    """
    Converte string de obrigatórios em lista.
    Ex: "[CLIENTE],[STATUS]" -> ["[CLIENTE]", "[STATUS]"]
    """

    if pd.isna(valor) or valor is None:
        return []

    valor = str(valor).strip()

    if not valor:
        return []

    return [
        item.strip().upper()
        for item in valor.split(",")
        if item.strip()
    ]


def obter_campos_obrigatorios(
    df_templates: pd.DataFrame,
    template_selecionado: str
) -> List[str]:
    """
    Retorna a lista de placeholders obrigatórios do template selecionado.
    """

    template_selecionado = str(template_selecionado).strip()

    if not template_selecionado:
        return []

    dados_template = df_templates[
        df_templates["Template"].fillna("").astype(str).str.strip() == template_selecionado
    ]

    if dados_template.empty:
        return []

    linha = dados_template.iloc[0]
    return _normalizar_obrigatorios(linha.get("Obrigatório", ""))


def gerar_mensagem(
    df_templates: pd.DataFrame,
    template_selecionado: str,
    valores_campos: Dict[str, str]
) -> ResultadoGeracao:
    """
    Gera a mensagem com base no template selecionado e valida os campos obrigatórios.
    """

    template_selecionado = str(template_selecionado).strip()

    if not template_selecionado:
        return ResultadoGeracao(
            sucesso=False,
            erro="Selecione um template."
        )

    dados_template = df_templates[
        df_templates["Template"].fillna("").astype(str).str.strip() == template_selecionado
    ]

    if dados_template.empty:
        return ResultadoGeracao(
            sucesso=False,
            erro="Template não encontrado."
        )

    linha = dados_template.iloc[0]

    obrigatorios = obter_campos_obrigatorios(df_templates, template_selecionado)

    faltantes = [
        campo
        for campo in obrigatorios
        if not str(valores_campos.get(campo, "")).strip()
    ]

    if faltantes:
        return ResultadoGeracao(
            sucesso=False,
            erro=f"Preencha: {', '.join(faltantes)}",
            campos_faltantes=faltantes
        )

    mensagem_base = str(linha.get("Message", ""))
    mensagem_final = mensagem_base

    for placeholder in PLACEHOLDERS:
        valor = str(valores_campos.get(placeholder, "")).strip()
        mensagem_final = mensagem_final.replace(placeholder, valor)

    return ResultadoGeracao(
        sucesso=True,
        mensagem=mensagem_final
    )