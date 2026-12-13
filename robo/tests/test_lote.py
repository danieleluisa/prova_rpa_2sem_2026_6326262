from decimal import Decimal

from modules.lote import (
    decidir_status,
    normalizar_data,
    normalizar_valor,
    processar_lote,
    validar_cnpj,
)

from modules.lote import (
    decidir_status,
    normalizar_data,
    normalizar_valor,
    validar_cnpj,
)


def test_normalizar_valor():
    assert normalizar_valor("1.250,00") == Decimal("1250.00")
    assert normalizar_valor("R$ 12.500,00") == Decimal("12500.00")
    assert normalizar_valor("830.40") == Decimal("830.40")
    assert normalizar_valor("450,9") == Decimal("450.9")


def test_normalizar_data():
    assert normalizar_data("25/12/2026") == "25/12/2026"
    assert normalizar_data("2026-12-25") == "25/12/2026"


def test_validar_cnpj():
    assert validar_cnpj("11.222.333/0001-81")
    assert not validar_cnpj("11.222.333/0001-82")


def test_decidir_status_aprovado():
    assert decidir_status(
        Decimal("1000"),
        True,
        "Tecnologia",
        Decimal("10000"),
        Decimal("5000"),
    ) == "APROVADO"


def test_decidir_status_auditoria_alcada():
    assert decidir_status(
        Decimal("15000"),
        True,
        "Tecnologia",
        Decimal("10000"),
        Decimal("5000"),
    ) == "AUDITORIA"


def test_decidir_status_auditoria_marketing():
    assert decidir_status(
        Decimal("6000"),
        True,
        "Marketing",
        Decimal("10000"),
        Decimal("5000"),
    ) == "AUDITORIA"


def test_decidir_status_rejeitado():
    assert decidir_status(
        Decimal("1000"),
        False,
        "Tecnologia",
        Decimal("10000"),
        Decimal("5000"),
    ) == "REJEITADO_CADASTRO"


def test_decidir_status_erro_critico():
    assert decidir_status(
        Decimal("0"),
        True,
        "Tecnologia",
        Decimal("10000"),
        Decimal("5000"),
    ) == "ERRO_CRITICO"

    assert decidir_status(
        Decimal("-100"),
        True,
        "Tecnologia",
        Decimal("10000"),
        Decimal("5000"),
    ) == "ERRO_CRITICO"

def test_processar_lote_interrompe_apos_erro_critico():
    linhas = [


                {
            "id_pagamento": "PG-0001",
            "cnpj_fornecedor": "11.222.333/0001-81",
            "valor": "100,00",
            "vencimento": "25/12/2026",
        },
        {
            "id_pagamento": "PG-0002",
            "cnpj_fornecedor": "11.222.333/0001-81",
            "valor": "-50,00",
            "vencimento": "26/12/2026",
        },
        {
            "id_pagamento": "PG-0003",
            "cnpj_fornecedor": "11.222.333/0001-81",
            "valor": "200,00",
            "vencimento": "27/12/2026",
        },
    ]

    fornecedores = {
        "11222333000181": {
            "razao_social": "Fornecedor Teste",
            "categoria": "Tecnologia",
            "email": "teste@example.com",
            "moeda": "BRL",
        }
    }

    resultados = processar_lote(
        linhas,
        fornecedores,
        Decimal("10000"),
        Decimal("5000"),
    )

    assert resultados[0]["status"] == "APROVADO"
    assert resultados[1]["status"] == "ERRO_CRITICO"
    assert resultados[2]["status"] == "NAO_PROCESSADO"