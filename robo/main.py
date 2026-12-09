import sys
from config.settings import Config, exibir_config
from modules.catalogo import executar_catalogo
from modules.desktop import executar_desktop
from modules.email_sender import executar_email
from modules.erp import executar_erp
from modules.estado import limpar_estado
from modules.faturas import executar_faturas
from modules.logger import configurar_logger
from modules.lote import executar_lotes
from modules.portal import executar_portal


def executar_tudo(cfg: Config, logger) -> None:
    executar_lotes(cfg, logger)
    executar_catalogo(cfg, logger)
    executar_faturas(cfg, logger)
    executar_erp(cfg, logger)
    executar_portal(cfg, logger)
    executar_email(cfg, logger)
    logger.info("Fluxo completo finalizado com sucesso.")


def menu_interativo(cfg: Config, logger, comandos: dict) -> int:
    opcoes = {
        "1": ("Configurações", "config"),
        "2": ("Lotes de pagamento", "lote"),
        "3": ("Catálogo de produtos", "catalogo"),
        "4": ("Faturas PDF e Excel", "faturas"),
        "5": ("Lançamento ERP (API)", "erp"),
        "6": ("Portal Web (Selenium)", "portal"),
        "7": ("Envio de e-mail", "email"),
        "8": ("ERP Desktop (PyAutoGUI)", "desktop"),
        "9": ("Executar tudo (exceto desktop)", "tudo"),
        "10": ("Limpar estado de idempotência", "--limpar-estado"),
    }

    while True:
        print("\n=== Robô RPA — ContaFácil BPO ===")
        for num, (desc, _) in opcoes.items():
            print(f"{num} - {desc}")
        print("0 - Sair")

        escolha = input("Escolha uma opção: ").strip()
        if escolha == "0":
            print("Encerrando robô.")
            return 0

        item = opcoes.get(escolha)
        if not item:
            print("Opção inválida. Tente novamente.")
            continue

        _, cmd = item
        try:
            comandos[cmd]()
        except Exception as exc:
            logger.error("Erro ao executar '%s': %s", cmd, exc)
            print(f"Erro ao executar '{cmd}': {exc}")


def main() -> int:
    try:
        cfg = Config()
        logger = configurar_logger(cfg.saida_dir / "logs")
    except Exception as exc:
        print(f"Erro ao inicializar configuração/logger: {exc}")
        return 1

    comandos = {
        "config": lambda: exibir_config(cfg),
        "lote": lambda: executar_lotes(cfg, logger),
        "catalogo": lambda: executar_catalogo(cfg, logger),
        "faturas": lambda: executar_faturas(cfg, logger),
        "erp": lambda: executar_erp(cfg, logger),
        "portal": lambda: executar_portal(cfg, logger),
        "email": lambda: executar_email(cfg, logger),
        "desktop": lambda: executar_desktop(cfg, logger),
        "tudo": lambda: executar_tudo(cfg, logger),
        "--limpar-estado": lambda: (
            limpar_estado(cfg.estado_file),
            logger.info("Estado de idempotência limpo em %s", cfg.estado_file),
            print("Estado limpo com sucesso."),
        ),
    }

    args = sys.argv[1:]
    if not args:
        return menu_interativo(cfg, logger, comandos)

    cmd = args[0]
    acao = comandos.get(cmd)
    if not acao:
        print(f"Comando desconhecido: {cmd}")
        print("Use: python main.py [config|lote|catalogo|faturas|erp|portal|email|desktop|tudo|--limpar-estado]")
        return 1

    try:
        acao()
        return 0
    except Exception as exc:
        logger.error("Falha na execução do comando '%s': %s", cmd, exc)
        print(f"Erro: {exc}")
        return 1


if __name__ == "__main__":
    sys.exit(main())