import csv
from pathlib import Path

import pyautogui


pyautogui.FAILSAFE = True
pyautogui.PAUSE = 0.3


def localizar_janela() -> object:
    janelas = pyautogui.getWindowsWithTitle(
        "ERP Legado - Contas a Pagar"
    )

    if not janelas:
        raise RuntimeError("Janela do ERP nao encontrada")

    janela = janelas[0]

    if janela.isMinimized:
        janela.restore()

    janela.activate()

    return janela


def capturar_tela(caminho: Path, janela: object) -> None:
    caminho.parent.mkdir(parents=True, exist_ok=True)

    pyautogui.screenshot(
        caminho,
        region=(
            janela.left,
            janela.top,
            janela.width,
            janela.height,
        ),
    )


def lancar_pagamento(
    id_pagamento: str,
    cnpj: str,
    valor: str,
    vencimento: str,
) -> None:
    janela = localizar_janela()

    capturar_tela(
        Path("saida/evidencias/desktop_antes.png"),
        janela,
    )

    pyautogui.write(id_pagamento)
    pyautogui.press("tab")

    pyautogui.write(cnpj)
    pyautogui.press("tab")

    valor = valor.replace(".", ",")
    pyautogui.write(valor)
    pyautogui.press("tab")

    pyautogui.write(vencimento)
    pyautogui.press("tab")

    pyautogui.press("space")

def processar_pagamentos(pagamentos):
    caminho_registros = Path("../sistema/registros/erp_desktop.csv")
    ids_registrados = set()

    if caminho_registros.exists():
        with caminho_registros.open(
            "r", encoding="utf-8", newline=""
        ) as arquivo:
            leitor = csv.DictReader(arquivo)
            ids_registrados = {
                linha["id_pagamento"] for linha in leitor
            }
    for pagamento in pagamentos:
             
        if pagamento["status"] != "APROVADO" or pagamento["id_pagamento"] in ids_registrados:
            continue
        lancar_pagamento(
            pagamento["id_pagamento"],
            pagamento["cnpj_fornecedor"],
            pagamento["valor"],
            pagamento["vencimento"],
        )