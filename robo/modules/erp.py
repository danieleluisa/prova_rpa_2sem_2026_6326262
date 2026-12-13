import time
from decimal import Decimal

import requests


def enviar_pagamentos(
    pagamentos: list[dict],
    url: str,
    token: str,
    logger=None,
) -> list[dict]:

    if not token:
        raise ValueError("Token do ERP nao configurado")

    sessao = requests.Session()
    sessao.headers.update({
        "Authorization": f"Bearer {token}",
        "Accept": "application/json",
    })

    resultados = []

    for pagamento in pagamentos:
        if pagamento["status"] != "APROVADO":
            continue

        corpo = {
            "numero": pagamento["id_pagamento"],
            "documento": pagamento["cnpj_fornecedor"],
            "vencimento": pagamento["vencimento"],
            "valor_brl": float(Decimal(str(pagamento["valor"]))),
        }

        for tentativa in range(3):
            try:
                resposta = sessao.post(
                    url,
                    json=corpo,
                    timeout=20,
                )
            except requests.RequestException as exc:
                if tentativa < 2:
                    time.sleep(1)
                    continue

                resultado = {
                    "numero": pagamento["id_pagamento"],
                    "status": "ERRO_CONEXAO",
                }
                resultados.append(resultado)

                if logger:
                    logger.error("Falha de conexao: %s", exc)

                break

            if resposta.status_code == 503:
                if tentativa < 2:
                    try:
                        espera = float(
                            resposta.headers.get("Retry-After", "1")
                        )
                    except ValueError:
                        espera = 1

                    time.sleep(max(espera, 1))
                    continue

                resultado = {
                    "numero": pagamento["id_pagamento"],
                    "status": "ERRO_503",
                }

            elif resposta.status_code == 201:
                dados = resposta.json()
                resultado = {
                    "numero": pagamento["id_pagamento"],
                    "status": "ENVIADO",
                    "id_erp": dados.get("id_erp"),
                }

            elif resposta.status_code == 409:
                resultado = {
                    "numero": pagamento["id_pagamento"],
                    "status": "DUPLICADO",
                }

            else:
                resultado = {
                    "numero": pagamento["id_pagamento"],
                    "status": f"ERRO_{resposta.status_code}",
                }

            resultados.append(resultado)

            if logger:
                logger.info(
                    "ERP %s: %s",
                    resultado["numero"],
                    resultado["status"],
                )

            break

    return resultados