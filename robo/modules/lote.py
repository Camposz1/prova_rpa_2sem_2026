import csv
import logging
import re
from datetime import datetime
from pathlib import Path
import pandas as pd
from config.settings import Config


def limpar_digitos(texto: str) -> str:
    return re.sub(r"\D", "", texto or "")


def formatar_cnpj(cnpj: str) -> str:
    d = limpar_digitos(cnpj)
    return f"{d[:2]}.{d[2:5]}.{d[5:8]}/{d[8:12]}-{d[12:]}"


def validar_cnpj(cnpj: str) -> bool:
    d = limpar_digitos(cnpj)
    if len(d) != 14 or d == d[0] * 14:
        return False

    def calc_digito(base: str, pesos: list[int]) -> str:
        soma = sum(int(a) * b for a, b in zip(base, pesos))
        resto = soma % 11
        return "0" if resto < 2 else str(11 - resto)

    p1 = [5, 4, 3, 2, 9, 8, 7, 6, 5, 4, 3, 2]
    p2 = [6] + p1
    return d[12] == calc_digito(d[:12], p1) and d[13] == calc_digito(d[:13], p2)


def normalizar_valor(valor_bruto: str) -> float | None:
    texto = (valor_bruto or "").strip().replace("R$", "").replace(" ", "")
    if not texto:
        return None
    if "," in texto:
        texto = texto.replace(".", "").replace(",", ".")
    try:
        return round(float(texto), 2)
    except ValueError:
        return None


def normalizar_data(data_bruta: str) -> str:
    texto = (data_bruta or "").strip()
    for fmt in ("%d/%m/%Y", "%Y-%m-%d"):
        try:
            return datetime.strptime(texto, fmt).strftime("%d/%m/%Y")
        except ValueError:
            continue
    return texto


def carregar_categorias_fornecedores(xlsx_path: Path) -> dict[str, str]:
    df = pd.read_excel(xlsx_path, dtype=str)
    mapa: dict[str, str] = {}
    for _, row in df.iterrows():
        doc = limpar_digitos(str(row.get("documento", row.get("cnpj", ""))))
        cat = str(row.get("categoria", "")).strip()
        if doc:
            mapa[doc] = cat
    return mapa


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
            for restante in linhas[idx + 1 :]:
                resultados.append(
                    {
                        "lote": nome_lote,
                        "id_pagamento": (restante.get("id_pagamento") or "").strip(),
                        "cnpj": "",
                        "valor": "",
                        "vencimento": "",
                        "status": "NAO_PROCESSADO",
                    }
                )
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
                logger.info("Lote %s | %s | APROVADO", nome_lote, id_pag)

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

    for nome in ["lote_01.csv", "lote_02.csv", "lote_03.csv"]:
        caminho = cfg.dados_dir / "lotes" / nome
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
            logger.info("Fim da tentativa de leitura de %s", nome)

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