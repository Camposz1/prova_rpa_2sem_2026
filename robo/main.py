import sys
from config.settings import Config, exibir_config
from modules.catalogo import executar_catalogo
from modules.desktop import executar_desktop
from modules.email_sender import executar_email
from modules.erp import executar_erp
from modules.faturas import executar_faturas
from modules.logger import configurar_logger
from modules.lote import executar_lotes
from modules.portal import executar_portal


def executar_tudo(cfg: Config, logger) -> None:
    executar_lotes(cfg, logger)
    executar_catalogo(cfg, logger)
    executar_faturas(cfg, logger)
    executar_erp(cfg, logger)
    executar_email(cfg, logger)
    executar_portal(cfg, logger)
    executar_desktop(cfg, logger)
    logger.info("Fluxo completo finalizado com sucesso.")


def main() -> int:
    cfg = Config()
    logger = configurar_logger(cfg.saida_dir / "logs")
    args = sys.argv[1:]

    if not args:
        print("Use: python main.py config | lote | catalogo | faturas | erp | email | portal | desktop | tudo")
        return 0

    cmd = args[0]
    comandos = {
        "config": lambda: exibir_config(cfg),
        "lote": lambda: executar_lotes(cfg, logger),
        "catalogo": lambda: executar_catalogo(cfg, logger),
        "faturas": lambda: executar_faturas(cfg, logger),
        "erp": lambda: executar_erp(cfg, logger),
        "email": lambda: executar_email(cfg, logger),
        "portal": lambda: executar_portal(cfg, logger),
        "desktop": lambda: executar_desktop(cfg, logger),
        "tudo": lambda: executar_tudo(cfg, logger),
    }

    acao = comandos.get(cmd)
    if not acao:
        print(f"Comando desconhecido: {cmd}")
        return 1

    acao()
    return 0


if __name__ == "__main__":
    sys.exit(main())