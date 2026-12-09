import csv
import logging
import time
from pathlib import Path
from urllib.parse import urljoin, urlparse
from urllib.robotparser import RobotFileParser

import requests
from bs4 import BeautifulSoup

from config.settings import Config


def _ler_robots(url_inicial: str, user_agent: str = "*") -> tuple[RobotFileParser, float]:
    parsed = urlparse(url_inicial)
    robots_url = f"{parsed.scheme}://{parsed.netloc}/robots.txt"
    rp = RobotFileParser()
    rp.set_url(robots_url)
    try:
        rp.read()
        delay = rp.crawl_delay(user_agent) or 0.0
    except Exception:
        delay = 0.0
    return rp, float(delay)


def executar_catalogo(cfg: Config, logger: logging.Logger) -> Path:
    url_atual: str | None = cfg.catalogo_url
    rp, delay = _ler_robots(url_atual)
    produtos: list[dict[str, str]] = []

    with requests.Session() as session:
        while url_atual:
            if not rp.can_fetch("*", url_atual):
                logger.warning("URL bloqueada pelo robots.txt: %s", url_atual)
                break

            resp = session.get(url_atual, timeout=cfg.timeout_segundos)
            if resp.status_code != 200:
                raise RuntimeError(f"Status HTTP inesperado em {url_atual}: {resp.status_code}")

            soup = BeautifulSoup(resp.text, "html.parser")
            for card in soup.select(".produto-card"):
                sku = card.select_one(".sku").get_text(strip=True)
                nome = " ".join(card.select_one(".produto-nome").get_text().split())
                fornecedor = card.select_one(".fornecedor").get_text(strip=True)
                promo_el = card.select_one(".preco--promocional")
                reg_el = card.select_one(".preco--regular")

                em_promo = "sim" if promo_el and promo_el.get_text(strip=True) else "nao"
                preco_raw = (promo_el if em_promo == "sim" else reg_el).get_text(strip=True)
                preco = preco_raw.replace("R$", "").replace(".", "").replace(",", ".").strip()

                produtos.append(
                    {
                        "sku": sku,
                        "nome": nome,
                        "fornecedor": fornecedor,
                        "preco": f"{float(preco):.2f}",
                        "em_promocao": em_promo,
                    }
                )

            prox = soup.select_one("a.proxima")
            url_atual = urljoin(resp.url, prox["href"]) if prox and prox.get("href") else None
            if url_atual and delay:
                time.sleep(delay)

    produtos.sort(key=lambda x: x["sku"])
    cfg.saida_dir.mkdir(parents=True, exist_ok=True)
    destino = cfg.saida_dir / "catalogo.csv"
    with destino.open("w", encoding="utf-8", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=["sku", "nome", "fornecedor", "preco", "em_promocao"])
        writer.writeheader()
        writer.writerows(produtos)

    logger.info("Catálogo salvo com %d produtos.", len(produtos))
    return destino