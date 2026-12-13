import csv
import time
from pathlib import Path
from urllib.parse import urljoin
from urllib.robotparser import RobotFileParser

import requests
from bs4 import BeautifulSoup


def carregar_robots(url_base: str) -> RobotFileParser:
    rp = RobotFileParser()
    robots_url = urljoin(url_base, "/robots.txt")
    rp.set_url(robots_url)
    rp.read()
    return rp


def coletar_catalogo(url_base: str, user_agent: str) -> list[dict]:
    robots = carregar_robots(url_base)
    sessao = requests.Session()
    sessao.headers.update({"User-Agent": user_agent})

    produtos = []
    url = url_base
    visitadas = set()
    intervalo = max(1, robots.crawl_delay(user_agent) or 1)

    while url and url not in visitadas:
        if not robots.can_fetch(user_agent, url):
            raise PermissionError(f"Acesso bloqueado: {url}")

        if visitadas:
            time.sleep(intervalo)

        resposta = sessao.get(url, timeout=20)
        resposta.raise_for_status()

        visitadas.add(url)
        sopa = BeautifulSoup(resposta.text, "html.parser")

        for card in sopa.select("article.produto-card"):
            promocional = card.select_one(".preco--promocional")
            regular = card.select_one(".preco--regular")
            preco = promocional or regular

            produtos.append({
                "sku": card.select_one(".sku").get_text(strip=True),
                "nome": card.select_one(".produto-nome").get_text(strip=True),
                "fornecedor": card.select_one(".fornecedor").get_text(strip=True),
                "preco": preco.get_text(strip=True),
                "promocional": "sim" if promocional else "nao",
            })

        proxima = sopa.select_one("a.proxima")

        if proxima:
            url = urljoin(url, proxima["href"])
        else:
            url = None

    return sorted(produtos, key=lambda produto: produto["sku"])


def salvar_catalogo(produtos: list[dict], destino: Path) -> None:
    destino.parent.mkdir(parents=True, exist_ok=True)

    campos = [
        "sku",
        "nome",
        "fornecedor",
        "preco",
        "promocional",
    ]

    with destino.open("w", encoding="utf-8-sig", newline="") as arquivo:
        escritor = csv.DictWriter(
            arquivo,
            fieldnames=campos,
            delimiter=";",
        )
        escritor.writeheader()
        escritor.writerows(produtos)
