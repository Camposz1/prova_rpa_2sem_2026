Aqui estão as versões completas e atualizadas dos dois arquivos, já corrigindo o corte do `README.md` e incluindo a seção **Controles e Riscos** no `PDD.md`.

---

### 1. `robo/README.md`

```markdown
# Robô RPA — Contas a Pagar (ContaFácil BPO)

**Aluno:** Gregório Gabriel de Campos  
**RA:** 6326108  

Solução modular de RPA em Python para automação ponta a ponta do fluxo de Contas a Pagar da ContaFácil BPO, cobrindo validação de lotes, coleta de catálogo, leitura de faturas em PDF com conversão cambial, lançamento em ERP (API e Desktop), aprovação em portal web e envio de relatório por e-mail.

---

## Pré-requisitos

- Python 3.10+
- Google Chrome instalado (para o módulo Selenium)
- Servidor de testes da prova em execução (`sistema/servidor.py`)
- ERP Legado aberto na tela para o módulo desktop (`sistema/erp_desktop.py`)

---

## Instalação e Configuração

1. Na pasta raiz do projeto (`prova_rpa_2sem_2026`), crie e ative o ambiente virtual e instale as dependências:

```powershell
python -m venv .venv
.\.venv\Scripts\activate
pip install -r robo\requirements.txt

```

2. Na pasta `robo/`, crie o arquivo `.env` a partir de `.env.example` e preencha as variáveis de ambiente (`RA_ALUNO`, URLs, credenciais, tokens e limites de alçada).

---

## Como Executar

Com o servidor de testes rodando (`python sistema/servidor.py`), execute os comandos dentro da pasta `robo/`:

```powershell
# Executa o fluxo completo (lote, catalogo, faturas, erp, portal e email)
python main.py tudo

# Executa do zero, limpando o estado de idempotência anterior
python main.py tudo --limpar-estado

# Executa o lançamento no ERP Legado (com sistema/erp_desktop.py aberto)
python main.py desktop

# Executa os testes unitários
pytest

```

Também é possível executar cada módulo isoladamente (`lote`, `catalogo`, `faturas`, `erp`, `portal`, `email`, `desktop`) ou abrir o menu interativo rodando `python main.py` sem argumentos.

---

## Arquitetura e Módulos

```text
robo/
├── config/
│   └── settings.py          # Configuração tipada carregada via .env
├── docs/
│   ├── PDD.md               # Documentação do processo, matriz de viabilidade e riscos
│   └── USO_DE_IA.md         # Declaração de uso de ferramentas de IA
├── estado/
│   └── estado.json          # Persistência de idempotência e retomada
├── modules/
│   ├── lote.py              # Validação de lotes CSV + regra de Marketing + break em ERRO_CRITICO
│   ├── catalogo.py          # Scraping paginado respeitando robots.txt e User-Agent com RA
│   ├── faturas.py           # Extração de PDFs via Regex, cotações assíncronas e Excel (com aba anomalias)
│   ├── erp.py               # Fila (Queue), 3 workers concorrentes, retry/backoff (503) e conflito (409)
│   ├── portal.py            # Selenium: login, paginação, Select, iframe, confirm e protocolo em nova aba
│   ├── desktop.py           # PyAutoGUI: lançamentos no ERP Legado com FAILSAFE e evidências PNG
│   ├── email_sender.py      # Envio do resumo por SMTP com anexo
│   ├── estado.py            # Leitura/escrita segura de estado.json
│   └── logger.py            # Logs rotativos em saida/logs/robo.log
├── saida/                   # CSVs, relatorio_faturas.xlsx, evidencias/ e logs/
├── tests/
│   └── test_lote.py         # Testes unitários das regras de lote
├── main.py                  # CLI e menu interativo
├── .env.example             # Modelo de variáveis de ambiente
└── requirements.txt         # Dependências do projeto

```

---

## Decisões Técnicas

1. **Configuração centralizada e fora do código (`config/settings.py`):** todas as URLs, credenciais, tokens, limites de alçada (`LIMITE_ALCADA`, `LIMITE_MARKETING`) e o `RA_ALUNO` são lidos dinamicamente do `.env`, permitindo que o robô rode em outros ambientes sem alterar código.
2. **Idempotência compartilhada (`estado.json`):** os módulos com efeito colateral (`erp`, `portal` e `desktop`) verificam e gravam chaves processadas em `estado/estado.json` (com `threading.Lock` nas etapas concorrentes), evitando duplicidade em reexecuções.
3. **Filtro de janelas no módulo Desktop (`modules/desktop.py`):** foi aplicada uma lista de exclusão de títulos (`TERMOS_IGNORAR_JANELA`) para impedir que o `PyAutoGUI` ative acidentalmente abas do editor de código ou terminais contendo a palavra "erp" no título.
4. **Concorrência controlada na API do ERP (`modules/erp.py`):** o processamento usa `queue.Queue` com 3 workers (`ERPWorker-1` a `3`) e retry com backoff exponencial para erros `503`/timeout, equilibrando velocidade e resiliência.

---

## Limitações Conhecidas e Melhorias Futuras

1. **Dependência de foco de janela e navegação por teclado no ERP Desktop (`modules/desktop.py`):**
O módulo exige que `sistema/erp_desktop.py` já esteja aberto e visível, preenchendo os campos via `Tab` e `Enter`. Se o usuário clicar fora da janela durante a execução ou se o layout do formulário mudar, os dados podem ser digitados no campo errado.
*Como corrigir:* Migrar a automação de teclado para UI Automation (`pywinauto`), identificando cada controle pela árvore de acessibilidade da janela, e adicionar a inicialização automática do executável caso a janela não esteja aberta.
2. **Persistência de idempotência em arquivo JSON local (`modules/estado.py`):**
O `estado.json` funciona bem em execuções locais únicas, mas pode corromper em caso de queda abrupta durante a gravação ou sofrer condição de corrida se duas instâncias do robô forem executadas simultaneamente.
*Como corrigir:* Substituir o arquivo JSON por um banco SQLite local com transações atômicas (ou escrita em arquivo temporário seguida de `os.replace` atômico) para garantir integridade mesmo em falhas inesperadas.

```

---

### 2. `robo/docs/PDD.md`

```markdown
# PDD — Process Definition Document
## Automação de Contas a Pagar — ContaFácil BPO

**Responsável:** Gregório Gabriel de Campos  
**RA:** 6326108  
**Versão:** 1.1  

---

## 1. Visão Geral e Objetivo

Automatizar ponta a ponta o fluxo operacional de **Contas a Pagar** da ContaFácil BPO, reduzindo erros manuais de digitação, tempo de processamento de lotes e faturas, e garantindo rastreabilidade por meio de logs rotativos, evidências visuais e controle de idempotência.

### Escopo
- **Dentro do escopo:** validação de lotes CSV, coleta de catálogo web, extração de faturas PDF com conversão cambial, lançamento em ERP via API REST, aprovação em portal web via Selenium, lançamento no ERP Legado Desktop via PyAutoGUI e envio de relatório por e-mail.
- **Fora do escopo:** aprovação manual de faturas acima do limite de alçada (`AGUARDANDO_HUMANO`), correção manual de PDFs corrompidos/digitalizados e tratamento decisório de lotes interrompidos por `ERRO_CRITICO`.

---

## 2. Descrição do Processo (AS-IS vs. TO-BE)

### Processo Atual (AS-IS)
Um analista financeiro recebe lotes de pagamento (`.csv`) e faturas (`.pdf`), consulta fornecedores em planilha (`.xlsx`), verifica preços no catálogo web, consulta cotações de moedas estrangeiras, lança manualmente os pagamentos no ERP (API e Desktop), aprova faturas no portal web interno e consolida um relatório em Excel para envio por e-mail ao gestor. O processo é repetitivo, sujeito a falhas humanas e lento em volumes maiores.

### Processo Automatizado (TO-BE)
1. **Validação de Lotes (`lote`):** lê `dados/lotes/*.csv`, cruza com `dados/fornecedores.xlsx`, aplica regras de alçada e de Marketing, interrompe o lote em `ERRO_CRITICO` e gera `robo/saida/lote_resultado.csv`.
2. **Coleta de Catálogo (`catalogo`):** percorre as páginas do catálogo respeitando `robots.txt` (`can_fetch` e `crawl_delay`) com `User-Agent` contendo o RA do `.env`, gerando `robo/saida/catalogo.csv`.
3. **Leitura de Faturas (`faturas`):** extrai campos via Regex dos PDFs em `dados/faturas/`, consulta cotações USD/EUR de forma assíncrona/paralela, registra PDFs corrompidos na aba `anomalias` e gera `robo/saida/relatorio_faturas.xlsx`.
4. **Lançamento via API (`erp`):** enfileira faturas válidas com `queue.Queue` e 3 workers concorrentes, aplicando retry com backoff exponencial para `503`/timeout, tratando `409` como já lançado e gerando `robo/saida/lancamentos_erp.csv`.
5. **Aprovação no Portal (`portal`):** realiza login via Selenium, extrai faturas paginadas, aprova itens dentro da alçada (com `Select`, `iframe`, `confirm` e captura de protocolo em nova aba) em `portal_aprovacoes.csv` e direciona itens acima da alçada para `portal_pendencias.csv`.
6. **Lançamento no ERP Legado (`desktop`):** ativa a janela `ERP Legado - Contas a Pagar`, lança os pagamentos aprovados via `PyAutoGUI`, salva evidências (`antes_primeiro_lancamento.png` e `depois_ultimo_lancamento.png`) e gera `robo/saida/desktop_resultado.csv`.
7. **Notificação (`email`):** envia e-mail de resumo com anexo ao servidor SMTP configurado.

---

## 3. Regras de Negócio e Tratamento de Exceções

| Tipo | Cenário | Ação do Robô |
|---|---|---|
| **Negócio** | Pagamento com `ERRO_CRITICO` no lote | Interrompe imediatamente o lote atual (`break`) e marca os registros restantes como `NAO_PROCESSADO`. |
| **Negócio** | Regra de Marketing / Limite de alçada | Aplica `LIMITE_MARKETING` e `LIMITE_ALCADA` lidos do `.env`, reprovando ou encaminhando para `AGUARDANDO_HUMANO`. |
| **Negócio** | Fatura em USD ou EUR | Converte para BRL com base na cotação retornada pela API de cotações. |
| **Técnica** | PDF corrompido ou ilegível | Captura a exceção, registra o arquivo na aba `anomalias` do Excel e prossegue com os demais PDFs. |
| **Técnica** | Instabilidade da API (`503` / timeout) | Executa retentativa com backoff exponencial até `MAX_RETRIES`. |
| **Técnica** | Conflito `409` ou reexecução | Consulta `estado/estado.json` e trata conflitos sem duplicar lançamentos (idempotência). |
| **Técnica** | Janela de erro ou ERP Desktop fechado | Registra erro no log rotativo e interrompe a etapa com mensagem clara. |

---

## 4. Controles e Riscos

| Risco | Controle Implementado | Mitigação / Contingência |
|---|---|---|
| **Quebra de alçada financeira** | Leitura dinâmica de `LIMITE_ALCADA` e `LIMITE_MARKETING` via `.env` (sem valores fixos no código). | Faturas acima da alçada nunca são aprovadas automaticamente; são registradas em `portal_pendencias.csv` com status `AGUARDANDO_HUMANO`. |
| **Segregação de funções** | O robô atua apenas na validação, lançamento e aprovação dentro da alçada automatizada, usando credenciais dedicadas (`robo.contas`). | Aprovações acima do limite exigem intervenção de um aprovador humano; o gestor recebe o resumo consolidado por e-mail para auditoria. |
| **Duplicidade de pagamentos** | Controle de idempotência em `estado/estado.json` (com `threading.Lock` nas etapas concorrentes) e tratamento de HTTP `409` na API do ERP. | Reexecuções pulam itens já lançados/aprovados, registrando o status sem reenviar requisições duplicadas. |
| **Interrupção abrupta da execução** | Retomada automática via `estado/estado.json`, logs rotativos (`robo.log`) e `FAILSAFE` ativo no `PyAutoGUI`. | Em caso de falha no meio do fluxo, o robô pode ser reexecutado e retoma apenas os itens pendentes. |
| **Divergência entre `estado.json` e sistema destino** | Uso de `--limpar-estado` para execuções após `--reset` do servidor e tratamento de `409` quando o registro já existe no ERP mas não está no JSON local. | Caso haja divergência manual, recomenda-se conciliar `robo/saida/` com `sistema/registros/` antes de reexecutar. |

---

## 5. Matriz de Viabilidade de Automação

Avaliação de cada etapa segundo critérios de RPA (**1 = Baixo** a **5 = Alto**):

| Etapa do Processo | Baseado em Regras | Dados Estruturados | Volume / Repetitividade | Estabilidade do Sistema | Viabilidade RPA | Decisão |
|---|:---:|:---:|:---:|:---:|:---:|---|
| **Validação de Lotes CSV** | 5 | 5 | 5 | 5 | **Alta** | Automatizar (Python / CSV) |
| **Coleta de Catálogo Web** | 5 | 4 | 4 | 4 | **Alta** | Automatizar (HTTP + BS4 + `robots.txt`) |
| **Extração de Faturas PDF + Câmbio** | 4 | 3 | 5 | 4 | **Alta** | Automatizar (Regex + aba `anomalias`) |
| **Lançamento no ERP via API** | 5 | 5 | 5 | 4 | **Alta** | Automatizar (API REST + fila + retry/backoff) |
| **Aprovação no Portal Web** | 4 | 4 | 4 | 4 | **Alta** | Automatizar (Selenium; acima da alçada vai para humano) |
| **Lançamento no ERP Legado Desktop** | 5 | 4 | 4 | 2 | **Média** | Automatizar com cautela (PyAutoGUI + evidências + `FAILSAFE`) |
| **Envio de Relatório por E-mail** | 5 | 5 | 5 | 5 | **Alta** | Automatizar (SMTP com anexo) |

### Conclusão da Viabilidade
O processo apresenta **alta viabilidade para RPA**, com regras claras, entradas majoritariamente estruturadas e alta repetitividade. O ponto de maior sensibilidade é o **ERP Legado Desktop**, por depender de interface gráfica e foco de janela — risco mitigado com `FAILSAFE`, filtro de janelas, idempotência e captura de evidências antes e depois dos lançamentos.

---

## 6. Sistemas, Entradas e Saídas

- **Entradas:** `dados/fornecedores.xlsx`, `dados/lotes/*.csv`, `dados/faturas/*.pdf` e variáveis de ambiente (`robo/.env`).
- **Sistemas:** Servidor web/API local (`sistema/servidor.py`), Portal Web, API de Cotações, API do ERP, ERP Legado Desktop (`sistema/erp_desktop.py`) e servidor SMTP.
- **Saídas (`robo/saida/`):** `lote_resultado.csv`, `catalogo.csv`, `relatorio_faturas.xlsx`, `lancamentos_erp.csv`, `portal_aprovacoes.csv`, `portal_pendencias.csv`, `desktop_resultado.csv`, `evidencias/*.png` e `logs/robo.log` (não versionado no Git).

```