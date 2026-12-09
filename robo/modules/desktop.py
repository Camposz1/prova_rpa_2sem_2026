import csv
import logging
import subprocess
import sys
import time
from pathlib import Path
import pyautogui
from config.settings import Config
from modules.estado import carregar_estado, salvar_estado


def _formatar_valor_desktop(valor: str) -> str:
    num = float(str(valor).replace("R$", "").replace(",", ".").strip())
    return f"{num:.2f}".replace(".", ",")


def executar_desktop(cfg: Config, logger: logging.Logger) -> Path:
    lote_csv = cfg.saida_dir / "lote_resultado.csv"
    if not lote_csv.exists():
        raise FileNotFoundError("Rode 'python main.py lote' antes de rodar o desktop.")

    estado_path = cfg.saida_dir / "estado.json"
    estado = carregar_estado(estado_path)
    estado.setdefault("desktop", {})

    with lote_csv.open("r", encoding="utf-8") as f:
        aprovados = [r for r in csv.DictReader(f) if r.get("status") == "APROVADO"]

    pendentes = [item for item in aprovados if item["id_pagamento"] not in estado["desktop"]]
    resultados: list[dict[str, str]] = []

    if not pendentes:
        logger.info("Desktop | Todos os pagamentos aprovados já foram lançados (idempotência).")
        for item in aprovados:
            resultados.append({"id_pagamento": item["id_pagamento"], "status": "JA_LANCADO"})
    else:
        pyautogui.FAILSAFE = True
        pyautogui.PAUSE = 0.15

        erp_script = cfg.saida_dir.parent.parent / "sistema" / "erp_desktop.py"
        if not erp_script.exists():
            raise FileNotFoundError(f"Arquivo não encontrado: {erp_script}")

        proc = subprocess.Popen([sys.executable, str(erp_script)])
        logger.info("Desktop | ERP Legado iniciado. Não mexa no mouse/teclado...")
        time.sleep(1.5)

        try:
            for item in aprovados:
                id_pag = item["id_pagamento"]
                if id_pag in estado["desktop"]:
                    resultados.append({"id_pagamento": id_pag, "status": "JA_LANCADO"})
                    continue

                valor_fmt = _formatar_valor_desktop(item["valor"])

                pyautogui.write(id_pag, interval=0.02)
                pyautogui.press("tab")
                pyautogui.write(item["cnpj"], interval=0.02)
                pyautogui.press("tab")
                pyautogui.write(valor_fmt, interval=0.02)
                pyautogui.press("tab")
                pyautogui.write(item["vencimento"], interval=0.02)
                pyautogui.press("enter")
                time.sleep(0.4)

                estado["desktop"][id_pag] = {
                    "cnpj": item["cnpj"],
                    "valor": valor_fmt,
                    "vencimento": item["vencimento"],
                }
                salvar_estado(estado_path, estado)
                resultados.append({"id_pagamento": id_pag, "status": "LANCADO"})
                logger.info("Desktop | %s lançado no ERP Legado.", id_pag)
        finally:
            time.sleep(0.5)
            proc.terminate()
            proc.wait(timeout=5)
            logger.info("Desktop | ERP Legado encerrado.")

    destino = cfg.saida_dir / "desktop_resultado.csv"
    with destino.open("w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=["id_pagamento", "status"])
        w.writeheader()
        w.writerows(sorted(resultados, key=lambda x: x["id_pagamento"]))
    return destino