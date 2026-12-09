import csv
import logging
import os
import queue
import threading
from pathlib import Path
import pandas as pd
import requests
from tenacity import retry, retry_if_exception_type, stop_after_attempt, wait_exponential
from config.settings import Config
from modules.estado import carregar_estado, salvar_estado


class ErroTemporarioERP(Exception):
    pass


@retry(
    stop=stop_after_attempt(5),
    wait=wait_exponential(multiplier=1, min=1, max=6),
    retry=retry_if_exception_type((ErroTemporarioERP, requests.RequestException)),
    reraise=True,
)
def _enviar_lancamento(url: str, payload: dict, headers: dict, timeout: int) -> tuple[int, dict]:
    resp = requests.post(url, json=payload, headers=headers, timeout=timeout)
    if resp.status_code in (429, 500, 502, 503, 504):
        raise ErroTemporarioERP(f"Status {resp.status_code}: {resp.text}")
    if resp.status_code == 409:
        return 409, resp.json()
    resp.raise_for_status()
    return resp.status_code, resp.json()


def _obter_token(cfg: Config) -> str:
    for attr in ("api_erp_token", "erp_token", "api_token", "token_erp"):
        val = getattr(cfg, attr, "")
        if val:
            return str(val)
    for env_key in ("API_ERP_TOKEN", "ERP_TOKEN", "API_TOKEN"):
        val = os.getenv(env_key, "")
        if val:
            return val
    return ""


def executar_erp(cfg: Config, logger: logging.Logger) -> Path:
    faturas_xlsx = cfg.saida_dir / "relatorio_faturas.xlsx"
    if not faturas_xlsx.exists():
        raise FileNotFoundError("Rode 'python main.py faturas' antes de rodar o ERP.")

    estado_path = cfg.saida_dir / "estado.json"
    estado = carregar_estado(estado_path)
    estado.setdefault("erp", {})

    df = pd.read_excel(faturas_xlsx, sheet_name="faturas", dtype=str)
    fila: queue.Queue[dict] = queue.Queue()
    for _, row in df.iterrows():
        fila.put(row.to_dict())

    api_url = getattr(cfg, "api_erp_url", "http://localhost:8000/api/erp/lancamentos")
    token = _obter_token(cfg)
    headers = {"Authorization": f"Bearer {token}"}
    resultados: list[dict] = []
    lock = threading.Lock()

    def worker() -> None:
        while True:
            try:
                item = fila.get_nowait()
            except queue.Empty:
                return

            numero = str(item["numero"])
            try:
                if numero in estado["erp"]:
                    logger.info("ERP | %s já lançado (idempotência), pulando.", numero)
                    with lock:
                        resultados.append({"numero": numero, "status": "JA_LANCADO"})
                    continue

                payload = {
                    "numero": numero,
                    "documento": str(item["documento"]),
                    "vencimento": str(item["vencimento"]),
                    "valor_brl": float(item["valor_brl"]),
                }
                status_code, resp = _enviar_lancamento(api_url, payload, headers, cfg.timeout_segundos)
                estado["erp"][numero] = resp
                salvar_estado(estado_path, estado)

                if status_code == 409:
                    logger.warning("ERP | %s já existia no servidor (409).", numero)
                    status_str = "DUPLICADO_409"
                else:
                    logger.info("ERP | %s lançado com sucesso (id_erp=%s).", numero, resp.get("id_erp"))
                    status_str = "LANCADO"

                with lock:
                    resultados.append({"numero": numero, "status": status_str})
            except Exception as exc:
                logger.error("ERP | Falha definitiva em %s: %s", numero, exc)
                with lock:
                    resultados.append({"numero": numero, "status": f"ERRO: {exc}"})
            finally:
                fila.task_done()

    threads = [threading.Thread(target=worker, name=f"ERPWorker-{i+1}") for i in range(3)]
    for t in threads:
        t.start()
    for t in threads:
        t.join()

    destino = cfg.saida_dir / "erp_resultado.csv"
    with destino.open("w", encoding="utf-8", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=["numero", "status"])
        writer.writeheader()
        writer.writerows(sorted(resultados, key=lambda x: x["numero"]))
    return destino