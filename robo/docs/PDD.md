Copie cada bloco **no seu respectivo arquivo** (para não misturar os dois como aconteceu da última vez). Ambos estão escritos em primeira pessoa, de forma direta e natural.

---

### Arquivo 1: `robo/README.md`

```markdown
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

```

Depois, dentro da pasta `robo/`, crie o arquivo `.env` usando o `.env.example` como base e preencha as variáveis (`RA_ALUNO`, URLs, credenciais, tokens e limites de alçada).

## Como executar

Com o servidor local rodando (`python sistema/servidor.py`), entre na pasta `robo/` e rode:

```powershell
# Fluxo principal completo (lote, catalogo, faturas, erp, portal e email)
python main.py tudo

# Fluxo completo do zero, limpando o estado salvo anteriormente
python main.py tudo --limpar-estado

# Lançamento no ERP Legado (com sistema/erp_desktop.py aberto)
python main.py desktop

# Testes automatizados
pytest

```

Também dá para rodar cada etapa separada (`lote`, `catalogo`, `faturas`, `erp`, `portal`, `email`, `desktop`) ou abrir o menu interativo rodando apenas `python main.py`.

## Estrutura do projeto

```text
robo/
├── config/
│   └── settings.py        # Leitura tipada das variáveis do .env
├── docs/
│   ├── PDD.md             # Documentação do processo, riscos e matriz de viabilidade
│   └── USO_DE_IA.md       # Registro de uso de ferramentas de IA
├── estado/
│   └── estado.json        # Controle de idempotência e retomada
├── modules/
│   ├── lote.py            # Validação de lotes CSV, regra de Marketing e parada em ERRO_CRITICO
│   ├── catalogo.py        # Coleta paginada respeitando robots.txt e User-Agent com RA
│   ├── faturas.py         # Leitura de PDFs com Regex, cotações em paralelo e Excel com aba anomalias
│   ├── erp.py             # Fila (Queue), 3 workers, retry com backoff (503) e tratamento de 409
│   ├── portal.py          # Automação Selenium (login, paginação, Select, iframe, confirm e nova aba)
│   ├── desktop.py         # PyAutoGUI no ERP Legado com FAILSAFE e prints de evidência
│   ├── email_sender.py    # Envio do e-mail de resumo com anexo via SMTP
│   ├── estado.py          # Persistência do estado de execução
│   └── logger.py          # Configuração de logs rotativos
├── saida/                 # CSVs gerados, relatorio_faturas.xlsx, evidencias/ e logs/
├── tests/
│   └── test_lote.py       # Testes unitários das regras de negócio do lote
├── main.py                # Ponto de entrada (CLI e menu interativo)
├── .env.example           # Modelo de variáveis de ambiente
└── requirements.txt       # Dependências Python

```

## Decisões técnicas

* **Tudo parametrizado no `.env`:** deixei credenciais, tokens, URLs, `RA_ALUNO`, `LIMITE_ALCADA` e `LIMITE_MARKETING` fora do código, carregados via `config/settings.py`. Assim o robô funciona normalmente quando rodado com outras configurações.
* **Idempotência com `estado.json`:** os módulos que gravam dados externos (`erp`, `portal` e `desktop`) consultam e atualizam `estado/estado.json` (com `threading.Lock` nas threads do ERP) para não duplicar lançamentos nem aprovações se o robô precisar rodar de novo.
* **Filtro de janelas no módulo Desktop:** durante os testes, percebi que a busca por "erp" no título da janela acabava ativando a aba do meu VS Code (`erp.py`). Por isso adicionei uma lista de termos ignorados (`TERMOS_IGNORAR_JANELA`) para garantir que só a janela real do ERP Legado seja ativada.
* **Fila com 3 workers na API do ERP:** usei `queue.Queue` com 3 threads e retry com backoff exponencial para lidar com os erros `503` sem travar o processamento nem perder controle das tentativas.

## Limitações conhecidas e o que eu faria para corrigir

1. **Dependência de foco de janela e navegação por `Tab` no ERP Desktop (`modules/desktop.py`):**
O módulo exige que o `erp_desktop.py` já esteja aberto na tela e preenche os campos usando atalhos de teclado (`Tab` e `Enter`). Se alguém clicar fora da janela durante a execução ou se a ordem dos campos mudar na tela, o robô pode digitar no lugar errado.
**Como corrigir:** trocar a navegação por teclado por UI Automation (como `pywinauto`), localizando cada campo pelo ID do controle na janela, e fazer o próprio módulo abrir o ERP automaticamente caso ele ainda não esteja rodando.
2. **Persistência de estado em arquivo JSON local (`modules/estado.py`):**
O `estado.json` resolve bem execuções locais de uma instância só, mas pode corromper se o processo cair bem na hora da escrita ou gerar conflito se duas instâncias do robô rodarem ao mesmo tempo.
**Como corrigir:** migrar o controle de estado para um banco SQLite local com transações atômicas (ou gravar primeiro em arquivo temporário e substituir via `os.replace`).

```

---

### Arquivo 2: `robo/docs/PDD.md`

```markdown
# PDD — Process Definition Document
## Automação de Contas a Pagar (ContaFácil BPO)

**Autor:** Gregório Gabriel de Campos  
**RA:** 6326108  

## 1. Objetivo e escopo

O objetivo deste projeto é automatizar o fluxo de Contas a Pagar da ContaFácil BPO para reduzir trabalho manual repetitivo, evitar erros de digitação e manter rastreabilidade completa das execuções (CSVs, relatório Excel, logs rotativos e evidências em imagem).

- **Dentro do escopo:** validação de lotes CSV, coleta de catálogo web, leitura de faturas PDF com conversão cambial, lançamento em ERP via API, aprovação no portal web, lançamento no ERP Legado Desktop e envio de resumo por e-mail.
- **Fora do escopo:** aprovação de faturas acima da alçada (que ficam pendentes para decisão humana), correção manual de PDFs corrompidos e resolução de erros críticos de lote.

## 2. Fluxo do processo (AS-IS e TO-BE)

### Como é feito manualmente (AS-IS)
Um analista financeiro recebe os lotes em CSV e as faturas em PDF, confere os fornecedores na planilha, consulta preços no catálogo, busca cotações de dólar e euro, faz os lançamentos no ERP (API e sistema legado desktop), aprova as faturas no portal web e monta um resumo para enviar por e-mail ao gestor.

### Como funciona automatizado (TO-BE)
1. **Validação de lotes (`lote`):** lê `dados/lotes/*.csv` e `dados/fornecedores.xlsx`, aplica as regras de alçada e de Marketing, para o lote imediatamente em caso de `ERRO_CRITICO` e grava `robo/saida/lote_resultado.csv`.
2. **Coleta de catálogo (`catalogo`):** percorre as páginas do catálogo respeitando `robots.txt` (`can_fetch` e `crawl_delay`) com `User-Agent` dinâmico contendo o RA do `.env`, gerando `robo/saida/catalogo.csv`.
3. **Leitura de faturas (`faturas`):** extrai os dados dos PDFs via Regex, busca as cotações USD/EUR em paralelo, registra arquivos com problema na aba `anomalias` e gera `robo/saida/relatorio_faturas.xlsx`.
4. **Lançamento via API (`erp`):** enfileira as faturas com `queue.Queue` e 3 workers, faz retry com backoff exponencial em caso de `503`/timeout, trata `409` sem duplicar e gera `robo/saida/lancamentos_erp.csv`.
5. **Aprovação no portal (`portal`):** faz login com Selenium, extrai as faturas paginadas, aprova o que está dentro da alçada (usando `Select`, `iframe`, `confirm` e captura do protocolo em nova aba) em `portal_aprovacoes.csv` e separa o que passa da alçada em `portal_pendencias.csv`.
6. **Lançamento no ERP Legado (`desktop`):** ativa a janela `ERP Legado - Contas a Pagar`, preenche os pagamentos aprovados com `PyAutoGUI`, salva os prints `antes_primeiro_lancamento.png` e `depois_ultimo_lancamento.png` em `robo/saida/evidencias/` e grava `robo/saida/desktop_resultado.csv`.
7. **Envio de resumo (`email`):** envia o e-mail consolidado com anexo via SMTP para o gestor.

## 3. Regras de negócio e exceções

| Tipo | Situação | Comportamento do robô |
|---|---|---|
| Negócio | `ERRO_CRITICO` em um lote | Interrompe o lote atual (`break`) e marca os itens seguintes do mesmo lote como `NAO_PROCESSADO`. |
| Negócio | Limite de Marketing e alçada | Lê `LIMITE_MARKETING` e `LIMITE_ALCADA` do `.env`; acima da alçada, encaminha para `AGUARDANDO_HUMANO`. |
| Negócio | Fatura em USD ou EUR | Converte o valor para BRL usando a cotação obtida na API. |
| Técnica | PDF corrompido ou ilegível | Captura a exceção, registra na aba `anomalias` do Excel e segue para o próximo arquivo. |
| Técnica | Erro `503` ou timeout na API | Reenvia com backoff exponencial até o limite de `MAX_RETRIES`. |
| Técnica | Reexecução ou HTTP `409` | Verifica `estado/estado.json` e trata conflito sem gerar lançamento duplicado. |
| Técnica | ERP Desktop fechado | Registra o erro no log e interrompe a etapa avisando para abrir o ERP antes. |

## 4. Controles e riscos

| Risco | Controle adotado | Ação de mitigação |
|---|---|---|
| **Quebra de alçada** | `LIMITE_ALCADA` e `LIMITE_MARKETING` são lidos dinamicamente do `.env`, sem valores fixos no código. | Faturas acima do limite não são aprovadas pelo robô e vão para `portal_pendencias.csv` (`AGUARDANDO_HUMANO`). |
| **Segregação de funções** | O robô usa credencial própria (`robo.contas`) e só aprova o que está dentro da alçada automatizada. | Valores acima do limite dependem de um aprovador humano; o gestor recebe o resumo por e-mail para conferência. |
| **Duplicidade de lançamentos** | Idempotência via `estado/estado.json` (com `threading.Lock` nas threads da API) e tratamento de retorno `409`. | Reexecuções pulam itens já lançados ou aprovados sem enviar requisições repetidas. |
| **Interrupção no meio do fluxo** | Retomada automática pelo `estado.json`, logs rotativos (`robo.log`) e `FAILSAFE` ativo no `PyAutoGUI`. | Se a execução parar por erro ou queda, basta rodar novamente para processar apenas o que faltou. |
| **Divergência entre `estado.json` e sistema destino** | Flag `--limpar-estado` para execuções após `--reset` do servidor e tratamento de `409` caso o registro já exista no ERP. | Em caso de alteração manual fora do robô, é necessário conciliar `robo/saida/` com `sistema/registros/` antes de reexecutar. |

## 5. Matriz de viabilidade

Critérios avaliados de **1 (baixo)** a **5 (alto)**:

| Etapa | Regras claras | Dados estruturados | Repetitividade | Estabilidade do sistema | Viabilidade | Decisão |
|---|:---:|:---:|:---:|:---:|:---:|---|
| Validação de lotes CSV | 5 | 5 | 5 | 5 | **Alta** | Automatizar |
| Coleta de catálogo web | 5 | 4 | 4 | 4 | **Alta** | Automatizar |
| Extração de faturas PDF + câmbio | 4 | 3 | 5 | 4 | **Alta** | Automatizar (com tratamento de anomalias) |
| Lançamento no ERP via API | 5 | 5 | 5 | 4 | **Alta** | Automatizar |
| Aprovação no portal web | 4 | 4 | 4 | 4 | **Alta** | Automatizar (acima da alçada vai para humano) |
| Lançamento no ERP Desktop | 5 | 4 | 4 | 2 | **Média** | Automatizar com `FAILSAFE` e evidências |
| Envio de relatório por e-mail | 5 | 5 | 5 | 5 | **Alta** | Automatizar |

No geral, o processo tem **alta viabilidade** para RPA por ser baseado em regras e muito repetitivo. A etapa mais sensível é o ERP Legado Desktop, por depender de interface gráfica e foco de janela — por isso ela conta com `FAILSAFE`, filtro de janela, idempotência e prints de evidência.

## 6. Entradas, sistemas e saídas

- **Entradas:** `dados/fornecedores.xlsx`, `dados/lotes/*.csv`, `dados/faturas/*.pdf` e `robo/.env`.
- **Sistemas:** `sistema/servidor.py` (Portal, Catálogo, API de Cotações, API do ERP e SMTP) e `sistema/erp_desktop.py`.
- **Saídas (`robo/saida/`):** `lote_resultado.csv`, `catalogo.csv`, `relatorio_faturas.xlsx`, `lancamentos_erp.csv`, `portal_aprovacoes.csv`, `portal_pendencias.csv`, `desktop_resultado.csv`, `evidencias/*.png` e `logs/robo.log` (fora do versionamento Git).

```