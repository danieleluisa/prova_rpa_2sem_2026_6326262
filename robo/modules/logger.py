import logging
from logging.handlers import RotatingFileHandler
from pathlib import Path


def configurar_logger(pasta_saida: Path) -> logging.Logger:
    logger = logging.getLogger("contafacil")
    logger.setLevel(logging.INFO)

    if logger.handlers:
        return logger

    pasta_logs = pasta_saida / "logs"
    pasta_logs.mkdir(parents=True, exist_ok=True)

    arquivo_log = pasta_logs / "robo.log"

    formato = logging.Formatter(
        "%(asctime)s | %(levelname)s | %(threadName)s | %(message)s"
    )

    arquivo_handler = RotatingFileHandler(
        arquivo_log,
        maxBytes=1_000_000,
        backupCount=3,
        encoding="utf-8",
    )
    arquivo_handler.setFormatter(formato)

    console_handler = logging.StreamHandler()
    console_handler.setFormatter(formato)

    logger.addHandler(arquivo_handler)
    logger.addHandler(console_handler)

    return logger