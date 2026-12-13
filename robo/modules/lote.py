import csv
from datetime import datetime
from decimal import Decimal, InvalidOperation
from pathlib import Path

from openpyxl import load_workbook


def normalizar_valor(valor: str) -> Decimal:
    valor = valor.strip()
    valor = valor.replace("R$", "").replace(" ", "")

    if "," in valor and "." in valor:
        if valor.rfind(",") > valor.rfind("."):
            valor = valor.replace(".", "").replace(",", ".")
        else:
            valor = valor.replace(",", "")
    elif "," in valor:
        partes = valor.split(",")
        if len(partes[-1]) <= 2:
            valor = valor.replace(".", "").replace(",", ".")
        else:
            valor = valor.replace(",", "")
    elif "." in valor:
        partes = valor.split(".")
        if len(partes[-1]) == 3 and len(partes) > 1:
            valor = valor.replace(".", "")

    try:
        resultado = Decimal(valor)
    except InvalidOperation as exc:
        raise ValueError("Valor invalido") from exc

    return resultado


def normalizar_data(data: str) -> str:
    data = data.strip()

    for formato in ("%d/%m/%Y", "%Y-%m-%d"):
        try:
            data_convertida = datetime.strptime(data, formato)
            return data_convertida.strftime("%d/%m/%Y")
        except ValueError:
            continue

    raise ValueError("Data invalida")

def normalizar_cnpj(cnpj: str) -> str:
    return "".join(char for char in cnpj if char.isdigit())

def validar_cnpj(cnpj: str) -> bool:
    cnpj = normalizar_cnpj(cnpj)

    if len(cnpj) != 14:
        return False

    if cnpj == cnpj[0] * 14:
        return False

    pesos_primeiro = [5, 4, 3, 2, 9, 8, 7, 6, 5, 4, 3, 2]
    soma = sum(
        int(digito) * peso
        for digito, peso in zip(cnpj[:12], pesos_primeiro)
    )
    resto = soma % 11
    digito1 = 0 if resto < 2 else 11 - resto

    pesos_segundo = [6, 5, 4, 3, 2, 9, 8, 7, 6, 5, 4, 3, 2]
    soma = sum(
        int(digito) * peso
        for digito, peso in zip(cnpj[:12] + str(digito1), pesos_segundo)
    )
    resto = soma % 11
    digito2 = 0 if resto < 2 else 11 - resto

    return cnpj[-2:] == f"{digito1}{digito2}"

def fornecedor_e_marketing(categoria: str) -> bool:
    return categoria.strip().lower() == "marketing"


def ler_lote(caminho: Path) -> list[dict[str, str]]:
    with caminho.open("r", encoding="utf-8-sig", newline="") as arquivo:
        leitor = csv.DictReader(arquivo, delimiter=";")
        return [
            {
                chave.strip(): valor.strip()
                for chave, valor in linha.items()
                if valor is not None
            }
            for linha in leitor
        ]


def carregar_fornecedores(caminho: Path) -> dict[str, dict[str, str]]:
    wb = load_workbook(caminho, read_only=True, data_only=True)
    ws = wb.active

    fornecedores = {}

    for linha in ws.iter_rows(min_row=2, values_only=True):
        documento, razao_social, categoria, email, moeda = linha
        documento = normalizar_cnpj(str(documento))

        fornecedores[documento] = {
            "razao_social": str(razao_social).strip(),
            "categoria": str(categoria).strip(),
            "email": str(email).strip(),
            "moeda": str(moeda).strip(),
        }

    return fornecedores 


def decidir_status(
    valor: Decimal,
    cnpj_valido: bool,
    categoria: str,
    limite_alcada: Decimal,
    limite_marketing: Decimal,
) -> str:
    if valor <= 0:
        return "ERRO_CRITICO"

    if not cnpj_valido:
        return "REJEITADO_CADASTRO"

    if valor > limite_alcada:
        return "AUDITORIA"

    if fornecedor_e_marketing(categoria) and valor > limite_marketing:
        return "AUDITORIA"

    return "APROVADO"

def processar_linha(
    linha: dict[str, str],
    fornecedores: dict[str, dict[str, str]],
    limite_alcada: Decimal,
    limite_marketing: Decimal,
) -> dict[str, str]:
    cnpj_original = linha["cnpj_fornecedor"]
    cnpj = normalizar_cnpj(cnpj_original)
    valor = normalizar_valor(linha["valor"])
    vencimento = normalizar_data(linha["vencimento"])
    cnpj_valido = validar_cnpj(cnpj)

    fornecedor = fornecedores.get(cnpj)

    if fornecedor is None:
        categoria = ""
    else:
        categoria = fornecedor["categoria"]

    status = decidir_status(
        valor,
        cnpj_valido,
        categoria,
        limite_alcada,
        limite_marketing,
    )

    return {
        "id_pagamento": linha["id_pagamento"],
        "cnpj_fornecedor": cnpj_original,
        "valor": f"{valor:.2f}",
        "vencimento": vencimento,
        "status": status,
    }

def processar_lote(
    linhas: list[dict[str, str]],
    fornecedores: dict[str, dict[str, str]],
    limite_alcada: Decimal,
    limite_marketing: Decimal,
    logger=None,
) -> list[dict[str, str]]:
    resultados = []
    interrompido = False

    for linha in linhas:
        if interrompido:
            resultado = {
                "id_pagamento": linha["id_pagamento"],
                "cnpj_fornecedor": linha["cnpj_fornecedor"],
                "valor": f"{normalizar_valor(linha['valor']):.2f}",
                "vencimento": normalizar_data(linha["vencimento"]),
                "status": "NAO_PROCESSADO",
            }
            resultados.append(resultado)

            if logger:
                logger.info(
                    "Pagamento %s: NAO_PROCESSADO",
                    resultado["id_pagamento"],
                )

            continue

        try:
            resultado = processar_linha
            resultado = processar_linha(
                linha,
                fornecedores,
                limite_alcada,
                limite_marketing,
            )
        except ValueError:
            resultado = {
                "id_pagamento": linha["id_pagamento"],
                "cnpj_fornecedor": linha["cnpj_fornecedor"],
                "valor": linha["valor"],
                "vencimento": linha["vencimento"],
                "status": "ERRO_CRITICO",
            }

        resultados.append(resultado)

        if logger:
            if resultado["status"] == "ERRO_CRITICO":
                logger.error(
                    "Pagamento %s: ERRO_CRITICO",
                    resultado["id_pagamento"],
                )
            elif resultado["status"] in {
                "AUDITORIA",
                "REJEITADO_CADASTRO",
            }:
                logger.warning(
                    "Pagamento %s: %s",
                    resultado["id_pagamento"],
                    resultado["status"],
                )
            else:
                logger.info(
                    "Pagamento %s: %s",
                    resultado["id_pagamento"],
                    resultado["status"],
                )

        if resultado["status"] == "ERRO_CRITICO":
            interrompido = True

    return resultados

def salvar_resultado(
    resultados: list[dict[str, str]],
    caminho: Path,
) -> None:
    colunas = [
        "id_pagamento",
        "cnpj_fornecedor",
        "valor",
        "vencimento",
        "status",
    ]

    caminho.parent.mkdir(parents=True, exist_ok=True)

    with caminho.open("w", encoding="utf-8-sig", newline="") as arquivo:
        escritor = csv.DictWriter(
            arquivo,
            fieldnames=colunas,
            delimiter=";",
        )
        escritor.writeheader()
        escritor.writerows(resultados)

def executar_lotes(
    pasta_dados: Path,
    caminho_fornecedores: Path,
    caminho_saida: Path,
    limite_alcada: Decimal,
    limite_marketing: Decimal,
    logger=None,
) -> list[dict[str, str]]:
    resultados = []

    if logger:
        logger.info("Inicio do processamento dos lotes")

    try:
        fornecedores = carregar_fornecedores(caminho_fornecedores)

        for numero in range(1, 4):
            caminho_lote = pasta_dados / f"lote_{numero:02d}.csv"

            if logger:
                logger.info("Inicio do lote %02d", numero)

            linhas = ler_lote(caminho_lote)

            resultados.extend(
                processar_lote(
                    linhas,
                    fornecedores,
                    limite_alcada,
                    limite_marketing,
                    logger,
                )
            )

        salvar_resultado(resultados, caminho_saida)
        return resultados

    except (OSError, ValueError) as exc:
        if logger:
            logger.error("Falha no processamento dos lotes: %s", exc)
        return resultados

    finally:
        if logger:
            logger.info("Fim da tentativa de processamento dos lotes")