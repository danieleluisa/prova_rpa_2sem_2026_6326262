import os
from dataclasses import dataclass, fields
from pathlib import Path

from dotenv import load_dotenv


BASE_DIR = Path(__file__).resolve().parents[2]

load_dotenv(BASE_DIR / "robo" / ".env")


def str_para_bool(valor: str) -> bool:
    return valor.strip().lower() in {"1", "true", "sim", "yes", "on"}


@dataclass(frozen=True)
class Settings:

    bot_name: str
    max_retries: int
    timeout_segundos: float
    modo_producao: bool

    portal_url: str
    portal_usuario: str
    portal_senha: str

    catalogo_url: str
    cotacao_usd_url: str
    cotacao_eur_url: str

    erp_url: str
    erp_token: str

    smtp_host: str
    smtp_port: int
    smtp_usuario: str
    smtp_senha: str
    email_remetente: str
    email_destinatario: str

    limite_alcada: float
    limite_marketing: float

    ra: str


def carregar_configuracao() -> Settings:

    return Settings(
        bot_name=os.getenv("BOT_NAME", "ContaFacilBot"),
        max_retries=int(os.getenv("MAX_RETRIES", "3")),
        timeout_segundos=float(os.getenv("TIMEOUT_SEGUNDOS", "30.0")),
        modo_producao=str_para_bool(
            os.getenv("MODO_PRODUCAO", "false")
        ),

        portal_url=os.getenv(
            "PORTAL_URL",
            "http://localhost:8000/portal",
        ),
        portal_usuario=os.getenv("PORTAL_USUARIO", ""),
        portal_senha=os.getenv("PORTAL_SENHA", ""),

        catalogo_url=os.getenv(
            "CATALOGO_URL",
            "http://localhost:8000/catalogo",
        ),
        cotacao_usd_url=os.getenv(
            "COTACAO_USD_URL",
            "http://localhost:8000/api/cotacao/USD-BRL",
        ),
        cotacao_eur_url=os.getenv(
            "COTACAO_EUR_URL",
            "http://localhost:8000/api/cotacao/EUR-BRL",
        ),

        erp_url=os.getenv(
            "ERP_URL",
            "http://localhost:8000/api/erp/lancamentos",
        ),
        erp_token=os.getenv("ERP_TOKEN", ""),

        smtp_host=os.getenv("SMTP_HOST", "localhost"),
        smtp_port=int(os.getenv("SMTP_PORT", "1025")),
        smtp_usuario=os.getenv("SMTP_USUARIO", ""),
        smtp_senha=os.getenv("SMTP_SENHA", ""),
        email_remetente=os.getenv("EMAIL_REMETENTE", ""),
        email_destinatario=os.getenv("EMAIL_DESTINATARIO", ""),

        limite_alcada=float(
            os.getenv("LIMITE_ALCADA", "10000.00")
        ),
        limite_marketing=float(
            os.getenv("LIMITE_MARKETING", "5000.00")
        ),

        ra=os.getenv("RA", ""),
    )


def configuracao_segura(config: Settings) -> dict[str, object]:
    campos_sensiveis = {
        "portal_senha",
        "erp_token",
        "smtp_senha",
    }

    resultado = {}

    for campo in fields(config):
        valor = getattr(config, campo.name)

        if campo.name in campos_sensiveis and valor:
            valor = "****"

        resultado[campo.name] = valor

    return resultado