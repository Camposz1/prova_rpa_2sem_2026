# PDD — Process Definition Document (RPA Contas a Pagar)

## 1. Visão Geral
- **Processo:** Automação do fluxo de Contas a Pagar — ContaFácil BPO.
- **Objetivo:** Automatizar a validação de lotes, coleta de catálogo, leitura de faturas em PDF com conversão cambial, lançamento em ERP via API, envio de relatório por e-mail, aprovação em portal web e lançamento em sistema desktop.
- **Execução:** Via linha de comando (`python main.py <modulo>` ou `python main.py tudo`).

## 2. Escopo e Módulos
| Módulo | Arquivo | Responsabilidade |
| :--- | :--- | :--- |
| Lotes | `modules/lote.py` | Leitura de CSVs, validação de CNPJ, normalização de datas/valores e classificação (`APROVADO`, `AUDITORIA`, `REJEITADO_CADASTRO`, `ERRO_CRITICO`). |
| Catálogo | `modules/catalogo.py` | Coleta de produtos via web scraping (`requests` + `BeautifulSoup`) e exportação para `saida/catalogo.csv`. |
| Faturas | `modules/faturas.py` | Extração de dados de PDFs (`pypdf`), consulta paralela de cotações USD/EUR (`httpx`) e geração de `saida/relatorio_faturas.xlsx`. |
| ERP | `modules/erp.py` | Envio concorrente de faturas para a API do ERP com controle de idempotência. |
| E-mail | `modules/email_sender.py` | Envio automático do relatório consolidado em anexo via SMTP. |
| Portal Web | `modules/portal.py` | Login, paginação, extração e aprovação de faturas no portal web via `Selenium`. |
| Desktop | `modules/desktop.py` | Lançamento dos pagamentos aprovados no aplicativo desktop via `PyAutoGUI`. |
| Suporte | `modules/estado.py`, `modules/logger.py`, `config/settings.py` | Persistência de estado (`estado.json`), logs estruturados e leitura de variáveis de ambiente (`.env`). |

## 3. Regras de Negócio e Controles
- **Idempotência:** Todos os lançamentos transacionais (ERP, Portal e Desktop) são registrados em `saida/estado.json`. Reexecuções pulam itens já processados para evitar duplicidade.
- **Segurança e LGPD:** Credenciais ficam isoladas em `.env` (ignorado pelo `.gitignore`, com modelo em `.env.example`) e endereços de e-mail são mascarados nos logs.
- **Qualidade:** Validações críticas de lote (CNPJ, datas, valores e regras de alçada/marketing) são cobertas por testes unitários em `tests/test_lote.py` (`pytest`).

## 4. Tratamento de Exceções
- Registros com dados inválidos ou erro crítico são registrados no log e no CSV de saída sem interromper o restante do lote.
- Falhas temporárias de rede ou carregamento de tela utilizam esperas explícitas e tratamento de exceções por módulo.