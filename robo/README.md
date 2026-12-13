# Robô RPA — Contas a Pagar

**Aluno:** Gregório Gabriel de Campos  
**RA:** 6326108  

Robô em Python para automatizar o processo de Contas a Pagar (lotes CSV, catálogo web, faturas em PDF, lançamentos no ERP via API e Desktop, aprovações no portal e envio de e-mail).

## Pré-requisitos
- Python 3.10+
- Google Chrome instalado
- Servidor de testes rodando (`sistema/servidor.py`)
- ERP Legado aberto para a etapa desktop (`sistema/erp_desktop.py`)

## Instalação e configuração
Na pasta raiz do projeto:

```powershell
python -m venv .venv
.\.venv\Scripts\activate
pip install -r robo\requirements.txt
```

Depois, copie `robo/.env.example` para `robo/.env` e preencha `RA_ALUNO`, URLs, credenciais e limites de alçada.

## Como executar
Dentro da pasta `robo/`:

```powershell
# Fluxo completo (lote, catalogo, faturas, erp, portal e email)
python main.py tudo

# Fluxo completo do zero (limpando estado anterior)
python main.py tudo --limpar-estado

# Etapa do ERP Legado (com sistema/erp_desktop.py aberto)
python main.py desktop

# Testes unitários
pytest
```

## Estrutura de pastas
- `config/`: leitura das configurações do `.env` (`settings.py`).
- `modules/`: módulos do robô (`lote`, `catalogo`, `faturas`, `erp`, `portal`, `desktop`, `email_sender`, `estado` e `logger`).
- `docs/`: `PDD.md` e `USO_DE_IA.md`.
- `saida/`: CSVs gerados, `relatorio_faturas.xlsx`, `evidencias/` e `logs/`.
- `tests/`: testes unitários (`test_lote.py`).

## Decisões e limitações
- **Configuração fora do código:** todas as credenciais, URLs e limites ficam no `.env`, sem valores fixos no código.
- **Idempotência:** o controle em `estado/estado.json` evita lançamentos e aprovações duplicadas em reexecuções.
- **Limitação 1 (ERP Desktop):** o `desktop.py` depende da janela estar em foco e navega via teclado (`Tab`/`Enter`). Para corrigir, trocaria por UI Automation (`pywinauto`).
- **Limitação 2 (`estado.json`):** por ser um arquivo JSON local, pode corromper se o robô cair durante a gravação. Para corrigir, migraria para SQLite ou escrita atômica com arquivo temporário.