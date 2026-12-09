import csv
import logging
import smtplib
from collections import Counter
from email.message import EmailMessage
from pathlib import Path

import pandas as pd

from config.settings import Config
from modules.logger import mascarar_email


def _contar_csv(caminho: Path, coluna_status: str | None = None) -> tuple[int, Counter]:
    if not caminho.exists():
        return 0, Counter()
    with caminho.open("r", encoding="utf-8", newline="") as f:
        linhas = list(csv.DictReader(f))
    if coluna_status:
        return len(linhas), Counter((r.get(coluna_status) or "").strip() for r in linhas)
    return len(linhas), Counter()


def _montar_corpo(cfg: Config) -> str:
    _, lotes_status = _contar_csv(cfg.saida_dir / "lote_resultado.csv", "status")
    total_produtos, _ = _contar_csv(cfg.saida_dir / "catalogo.csv")
    _, erp_status = _contar_csv(cfg.saida_dir / "lancamentos_erp.csv", "status")
    _, portal_status = _contar_csv(cfg.saida_dir / "portal_aprovacoes.csv", "status")

    qtd_faturas = qtd_pendencias = qtd_anomalias = 0
    xlsx = cfg.saida_dir / "relatorio_faturas.xlsx"
    if xlsx.exists():
        xls = pd.ExcelFile(xlsx)
        if "faturas" in xls.sheet_names:
            qtd_faturas = len(pd.read_excel(xls, "faturas"))
        if "pendencias" in xls.sheet_names:
            qtd_pendencias = len(pd.read_excel(xls, "pendencias"))
        if "anomalias" in xls.sheet_names:
            qtd_anomalias = len(pd.read_excel(xls, "anomalias"))

    linhas_lote = "\n".join(f"  - {st}: {qtd}" for st, qtd in sorted(lotes_status.items())) or "  - Sem registros"
    linhas_erp = "\n".join(f"  - {st}: {qtd}" for st, qtd in sorted(erp_status.items())) or "  - Sem registros"
    linhas_portal = "\n".join(f"  - {st}: {qtd}" for st, qtd in sorted(portal_status.items())) or "  - Sem registros"

    return (
        "Olá,\n\n"
        "Segue em anexo o relatório consolidado do robô RPA — ContaFácil BPO.\n\n"
        "Resumo da execução:\n"
        f"- Pagamentos por status (Lotes):\n{linhas_lote}\n"
        f"- Faturas (PDF/Excel): {qtd_faturas} lidas | {qtd_pendencias} pendentes | {qtd_anomalias} com anomalias\n"
        f"- Lançamentos no ERP:\n{linhas_erp}\n"
        f"- Aprovações no Portal:\n{linhas_portal}\n"
        f"- Produtos coletados no Catálogo: {total_produtos}\n\n"
        "Atenciosamente,\n"
        "Robô ContaFácil BPO"
    )


def executar_email(cfg: Config, logger: logging.Logger) -> None:
    anexo = cfg.saida_dir / "relatorio_faturas.xlsx"
    if not anexo.exists():
        raise FileNotFoundError("Rode 'python main.py faturas' antes de enviar o e-mail.")

    remetente = getattr(cfg, "email_remetente", "robo@contafacil.com.br")
    destinatario = getattr(cfg, "email_destinatario", "financeiro@contafacil.com.br")
    smtp_host = getattr(cfg, "smtp_host", "localhost")
    smtp_port = int(getattr(cfg, "smtp_port", 1025))
    smtp_tls = bool(getattr(cfg, "smtp_tls", False))
    smtp_user = getattr(cfg, "smtp_user", "") or ""
    smtp_pass = getattr(cfg, "smtp_pass", "") or ""

    msg = EmailMessage()
    msg["Subject"] = f"[RPA] Relatório Consolidado - ContaFácil BPO (RA {cfg.ra_aluno})"
    msg["From"] = remetente
    msg["To"] = destinatario
    msg.set_content(_montar_corpo(cfg))

    msg.add_attachment(
        anexo.read_bytes(),
        maintype="application",
        subtype="vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        filename=anexo.name,
    )

    with smtplib.SMTP(smtp_host, smtp_port, timeout=cfg.timeout_segundos) as smtp:
        if smtp_tls:
            smtp.starttls()
        if smtp_user and smtp_pass:
            smtp.login(smtp_user, smtp_pass)
        smtp.send_message(msg)

    logger.info("E-mail enviado com anexo para %s", mascarar_email(destinatario))