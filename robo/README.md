# Robô RPA — Contas a Pagar (ContaFácil BPO)

Solução modular de RPA em Python para automação do fluxo de Contas a Pagar (validação de lotes, coleta de catálogo, leitura de faturas em PDF com câmbio, lançamento em ERP via API, aprovação em portal web, lançamento em aplicativo desktop e envio de relatório por e-mail).

## Pré-requisitos
- Python 3.10+
- Google Chrome instalado (para o módulo Selenium)
- Servidor de testes da prova em execução (`sistema/servidor.py`)

## Instalação
Na pasta `robo/`:

```powershell
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt