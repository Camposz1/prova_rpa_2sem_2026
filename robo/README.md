# Robô RPA — Contas a Pagar (ContaFácil BPO)

**Aluno:** Gregório Gabriel de Campos  
**RA:** 6326108  

Este projeto é a minha solução em Python para automatizar o fluxo de Contas a Pagar da ContaFácil BPO. O robô executa desde a validação dos lotes em CSV e raspagem do catálogo até a leitura de faturas em PDF com conversão de câmbio, lançamentos no ERP (API e Desktop), aprovações no portal web e envio de resumo por e-mail.

## Pré-requisitos

- Python 3.10 ou superior
- Google Chrome instalado (usado pelo Selenium no módulo do portal)
- Servidor de testes da prova rodando (`sistema/servidor.py`)
- ERP Legado aberto na tela antes de rodar o módulo desktop (`sistema/erp_desktop.py`)

## Instalação e configuração

Na pasta raiz do repositório (`prova_rpa_2sem_2026`), crie e ative o ambiente virtual e instale as dependências:

```powershell
python -m venv .venv
.\.venv\Scripts\activate
pip install -r robo\requirements.txt