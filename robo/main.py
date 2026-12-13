from modules.erp import enviar_pagamentos
import argparse
from decimal import Decimal
from pathlib import Path
from config.settings import carregar_configuracao, configuracao_segura
from modules.catalogo import coletar_catalogo, salvar_catalogo
from modules.desktop import processar_pagamentos
from modules.lote import executar_lotes
from modules.logger import configurar_logger


COMANDOS = [
    "config",
    "lote",
    "desktop",
    "catalogo",
    "faturas",
    "erp",
    "portal",
    "email",
    "tudo",
]


def criar_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description="Robo de Contas a Pagar da ContaFacil BPO"
    )
    parser.add_argument(
        "comando",
        nargs="?",
        choices=COMANDOS,
        help="Comando a ser executado",
    )
    return parser

def main() -> int:
    parser = criar_parser()
    args = parser.parse_args()

    if args.comando:
        if args.comando == "config":
            config = carregar_configuracao()

            for nome, valor in configuracao_segura(config).items():
                print(f"{nome}: {valor}")

            return 0

        if args.comando == "erp":
            config = carregar_configuracao()
            logger = configurar_logger(Path("saida"))

            resultados = executar_lotes(
                Path("../dados/lotes"),
                Path("../dados/fornecedores.xlsx"),
                Path("saida/lote_resultado.csv"),
                Decimal(str(config.limite_alcada)),
                Decimal(str(config.limite_marketing)),
                logger,
            )

            enviados = enviar_pagamentos(
                resultados,
                config.erp_url,
                config.erp_token,
                logger,
            )

            print("Resultados enviados:", len(enviados))

            return 0

        if args.comando == "catalogo":
            url_base = "http://localhost:8000/catalogo/"
            user_agent = "ContaFacilBot/1.0"

            produtos = coletar_catalogo(url_base, user_agent)
            salvar_catalogo(produtos, Path("saida/catalogo.csv"))

            print(f"Produtos coletados: {len(produtos)}")

            return 0

        if args.comando == "desktop":
            config = carregar_configuracao()
            logger = configurar_logger(Path("saida"))
            resultados = executar_lotes(
                Path("../dados/lotes"),
                Path("../dados/fornecedores.xlsx"),
                Path("saida/lote_resultado.csv"),
                Decimal(str(config.limite_alcada)),
                Decimal(str(config.limite_marketing)),
                logger,
                )
            processar_pagamentos(resultados)

            return 0

        if args.comando == "lote":
            config = carregar_configuracao()
            logger = configurar_logger(Path("saida"))

            executar_lotes(
                Path("../dados/lotes"),
                Path("../dados/fornecedores.xlsx"),
                Path("saida/lote_resultado.csv"),
                Decimal(str(config.limite_alcada)),
                Decimal(str(config.limite_marketing)),
                logger,
            )

            return 0

        print(f"Comando selecionado: {args.comando}")
        return 0

    while True:
        print()
        print("ContaFacil BPO - RPA de Contas a Pagar")
        print()

        for indice, comando in enumerate(COMANDOS, start=1):
            print(f"{indice} - {comando}")

        print("0 - Sair")

        opcao = input("Escolha uma opcao: ").strip()

        if opcao == "0":
            return 0

        if opcao.isdigit():
            indice = int(opcao)

            if 1 <= indice <= len(COMANDOS):
                comando = COMANDOS[indice - 1]

                if comando == "config":
                    config = carregar_configuracao()

                    for nome, valor in configuracao_segura(config).items():
                        print(f"{nome}: {valor}")

                elif comando == "lote":
                    config = carregar_configuracao()
                    logger = configurar_logger(Path("saida"))

                    executar_lotes(
                        Path("../dados/lotes"),
                        Path("../dados/fornecedores.xlsx"),
                        Path("saida/lote_resultado.csv"),
                        Decimal(str(config.limite_alcada)),
                        Decimal(str(config.limite_marketing)),
                        logger,
                    )

                else:
                    print(f"Comando selecionado: {comando}")

                continue

        print("Opcao invalida.")
if __name__ == "__main__":
    raise SystemExit(main())