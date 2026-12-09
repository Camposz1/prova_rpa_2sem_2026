def processar_linhas_lote(
    nome_lote: str,
    linhas: list[dict[str, str]],
    categorias: dict[str, str],
    limite_alcada: float,
    limite_marketing: float,
    logger: logging.Logger | None = None,
) -> list[dict[str, str]]:
    resultados: list[dict[str, str]] = []

    for idx, linha in enumerate(linhas):
        id_pag = (linha.get("id_pagamento") or "").strip()
        cnpj_raw = (linha.get("cnpj_fornecedor") or "").strip()
        val_raw = (linha.get("valor") or "").strip()
        venc_raw = (linha.get("vencimento") or "").strip()

        valor = normalizar_valor(val_raw)
        if valor is None or valor <= 0:
            resultados.append(
                {
                    "lote": nome_lote,
                    "id_pagamento": id_pag,
                    "cnpj": "",
                    "valor": "",
                    "vencimento": "",
                    "status": "ERRO_CRITICO",
                }
            )
            if logger:
                logger.error("Lote %s | %s | ERRO_CRITICO", nome_lote, id_pag)
                logger.info("Registro processado: Lote %s | %s | ERRO_CRITICO", nome_lote, id_pag)
            for restante in linhas[idx + 1 :]:
                id_rest = (restante.get("id_pagamento") or "").strip()
                resultados.append(
                    {
                        "lote": nome_lote,
                        "id_pagamento": id_rest,
                        "cnpj": "",
                        "valor": "",
                        "vencimento": "",
                        "status": "NAO_PROCESSADO",
                    }
                )
                if logger:
                    logger.info("Registro processado: Lote %s | %s | NAO_PROCESSADO", nome_lote, id_rest)
            break

        venc = normalizar_data(venc_raw)
        val_str = f"{valor:.2f}"

        if not validar_cnpj(cnpj_raw):
            resultados.append(
                {
                    "lote": nome_lote,
                    "id_pagamento": id_pag,
                    "cnpj": cnpj_raw,
                    "valor": val_str,
                    "vencimento": venc,
                    "status": "REJEITADO_CADASTRO",
                }
            )
            if logger:
                logger.warning("Lote %s | %s | REJEITADO_CADASTRO", nome_lote, id_pag)
                logger.info("Registro processado: Lote %s | %s | REJEITADO_CADASTRO", nome_lote, id_pag)
            continue

        cnpj_fmt = formatar_cnpj(cnpj_raw)
        cnpj_dig = limpar_digitos(cnpj_raw)

        if valor > limite_alcada:
            status = "AUDITORIA"
            if logger:
                logger.warning("Lote %s | %s | AUDITORIA (alcada)", nome_lote, id_pag)
        elif categorias.get(cnpj_dig) == "Marketing" and valor > limite_marketing:
            status = "AUDITORIA"
            if logger:
                logger.warning("Lote %s | %s | AUDITORIA (marketing)", nome_lote, id_pag)
        else:
            status = "APROVADO"

        if logger:
            logger.info("Registro processado: Lote %s | %s | %s", nome_lote, id_pag, status)

        resultados.append(
            {
                "lote": nome_lote,
                "id_pagamento": id_pag,
                "cnpj": cnpj_fmt,
                "valor": val_str,
                "vencimento": venc,
                "status": status,
            }
        )

    return resultados


def executar_lotes(cfg: Config, logger: logging.Logger) -> Path:
    categorias = carregar_categorias_fornecedores(cfg.dados_dir / "fornecedores.xlsx")
    todos: list[dict[str, str]] = []

    pasta_lotes = cfg.dados_dir / "lotes"
    arquivos_lote = sorted(pasta_lotes.glob("*.csv"))

    for caminho in arquivos_lote:
        try:
            with caminho.open("r", encoding="utf-8") as f:
                linhas = list(csv.DictReader(f, delimiter=";"))
            todos.extend(
                processar_linhas_lote(
                    caminho.stem,
                    linhas,
                    categorias,
                    cfg.limite_alcada,
                    cfg.limite_marketing,
                    logger,
                )
            )
        except OSError as exc:
            logger.error("Falha ao abrir %s: %s", caminho, exc)
        finally:
            logger.info("Fim da tentativa de leitura de %s", caminho.name)

    cfg.saida_dir.mkdir(parents=True, exist_ok=True)
    destino = cfg.saida_dir / "lote_resultado.csv"
    with destino.open("w", encoding="utf-8", newline="") as f:
        writer = csv.DictWriter(
            f,
            fieldnames=["lote", "id_pagamento", "cnpj", "valor", "vencimento", "status"],
        )
        writer.writeheader()
        writer.writerows(todos)
    return destino