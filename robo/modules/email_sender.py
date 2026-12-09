import logging
import smtplib
from email.message import EmailMessage
from config.settings import Config
from modules.logger import mascarar_email


def executar_email(cfg: Config, logger: logging.Logger) -> None:
    anexo = cfg.saida_dir / "relatorio_faturas.xlsx"
    if not anexo.exists():
        raise FileNotFoundError("Rode 'python main.py faturas' antes de enviar o e-mail.")

    remetente = getattr(cfg, "email_remetente", "robo@contafacil.com.br")
    destinatario = getattr(cfg, "email_destinatario", "financeiro@contafacil.com.br")
    smtp_host = getattr(cfg, "smtp_host", "localhost")
    smtp_port = int(getattr(cfg, "smtp_port", 1025))

    msg = EmailMessage()
    msg["Subject"] = f"Relatório de Faturas - ContaFacil BPO (RA {cfg.ra_aluno})"
    msg["From"] = remetente
    msg["To"] = destinatario
    msg.set_content(
        "Olá,\n\nSegue em anexo o relatório consolidado de faturas processadas pelo robô.\n\nAtenciosamente,\nRobô ContaFacil BPO"
    )

    msg.add_attachment(
        anexo.read_bytes(),
        maintype="application",
        subtype="vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        filename=anexo.name,
    )

    with smtplib.SMTP(smtp_host, smtp_port, timeout=cfg.timeout_segundos) as smtp:
        smtp.send_message(msg)

    logger.info("E-mail enviado com anexo para %s", mascarar_email(destinatario))