# PDD — Process Definition Document
## Automação de Contas a Pagar (ContaFácil BPO)

**Autor:** Gregório Gabriel de Campos  
**RA:** 6326108  

## 1. Objetivo e escopo

Automatizar o fluxo de Contas a Pagar da ContaFácil BPO em Python, reduzindo trabalho manual repetitivo, erros de digitação e garantindo rastreabilidade por meio de arquivos CSV, relatório Excel, logs rotativos e evidências em imagem.

- **Dentro do escopo:** validação de lotes CSV, coleta de catálogo web, leitura de faturas PDF com conversão cambial, lançamento no ERP via API, aprovação no portal web, lançamento no ERP Legado Desktop e envio de resumo por e-mail.
- **Fora do escopo:** aprovação de faturas acima da alçada (encaminhadas para decisão humana), correção manual de PDFs corrompidos e resolução de lotes interrompidos por `ERRO_CRITICO`.

## 2. Fluxo do processo (AS-IS e TO-BE)

### Processo manual (AS-IS)
Um analista financeiro recebe lotes em CSV e faturas em PDF, confere fornecedores na planilha, consulta preços no catálogo web, verifica cotações de USD/EUR, lança pagamentos no ERP (API e Desktop), aprova faturas no portal web e envia um resumo por e-mail ao gestor.

### Processo automatizado (TO-BE)
1. **Validação de lotes (`lote`):** lê `dados/lotes/*.csv` e `dados/fornecedores.xlsx`, aplica regras de alçada e de Marketing, interrompe o lote em `ERRO_CRITICO` e gera `robo/saida/lote_resultado.csv`.
2. **Coleta de catálogo (`catalogo`):** percorre as páginas do catálogo respeitando `robots.txt` (`can_fetch` e `crawl_delay`) com `User-Agent` contendo o RA do `.env`, gerando `robo/saida/catalogo.csv`.
3. **Leitura de faturas (`faturas`):** extrai dados dos PDFs via Regex, busca cotações USD/EUR em paralelo, registra arquivos com erro na aba `anomalias` e gera `robo/saida/relatorio_faturas.xlsx`.
4. **Lançamento via API (`erp`):** enfileira faturas com `queue.Queue` e 3 workers, aplica retry com backoff exponencial em `503`/timeout, trata `409` sem duplicar e gera `robo/saida/lancamentos_erp.csv`.
5. **Aprovação no portal (`portal`):** faz login com Selenium, lê faturas paginadas, aprova itens dentro da alçada (com `Select`, `iframe`, `confirm` e captura de protocolo em nova aba) em `portal_aprovacoes.csv` e separa itens acima da alçada em `portal_pendencias.csv`.
6. **Lançamento no ERP Legado (`desktop`):** ativa a janela `ERP Legado - Contas a Pagar`, lança os pagamentos aprovados com `PyAutoGUI`, salva `antes_primeiro_lancamento.png` e `depois_ultimo_lancamento.png` em `robo/saida/evidencias/` e gera `robo/saida/desktop_resultado.csv`.
7. **Envio de resumo (`email`):** envia e-mail consolidado com anexo via SMTP ao gestor.

## 3. Regras de negócio e exceções

| Tipo | Situação | Ação do robô |
|---|---|---|
| Negócio | `ERRO_CRITICO` no lote | Para o lote atual (`break`) e marca os registros restantes do lote como `NAO_PROCESSADO`. |
| Negócio | Alçada e regra de Marketing | Lê `LIMITE_ALCADA` e `LIMITE_MARKETING` do `.env`; acima da alçada vai para `AGUARDANDO_HUMANO`. |
| Negócio | Fatura em USD ou EUR | Converte para BRL usando a cotação da API. |
| Técnica | PDF corrompido ou ilegível | Captura a exceção, registra na aba `anomalias` do Excel e continua nos demais PDFs. |
| Técnica | Erro `503` ou timeout na API | Faz retentativa com backoff exponencial até `MAX_RETRIES`. |
| Técnica | Reexecução ou HTTP `409` | Consulta `estado/estado.json` e trata conflito sem duplicar lançamentos. |
| Técnica | ERP Desktop fechado | Registra erro no log e interrompe a etapa avisando para abrir o ERP antes. |

## 4. Controles e riscos

| Risco | Controle implementado | Mitigação |
|---|---|---|
| **Quebra de alçada** | `LIMITE_ALCADA` e `LIMITE_MARKETING` lidos do `.env`, sem valores fixos no código. | Faturas acima do limite não são aprovadas automaticamente e vão para `portal_pendencias.csv` (`AGUARDANDO_HUMANO`). |
| **Segregação de funções** | O robô usa credencial dedicada (`robo.contas`) e só aprova dentro da alçada automatizada. | Valores acima do limite exigem aprovador humano; o gestor recebe o resumo por e-mail para auditoria. |
| **Duplicidade de pagamentos** | Idempotência em `estado/estado.json` (com `threading.Lock` na etapa concorrente) e tratamento de HTTP `409`. | Reexecuções pulam itens já processados sem reenviar lançamentos duplicados. |
| **Interrupção no meio do fluxo** | Retomada automática pelo `estado.json`, logs rotativos (`robo.log`) e `FAILSAFE` ativo no `PyAutoGUI`. | Em caso de parada inesperada, basta reexecutar para processar apenas o que ficou pendente. |
| **Divergência entre `estado.json` e sistema destino** | Flag `--limpar-estado` para execuções após `--reset` do servidor e tratamento de `409` quando o registro já existe no ERP. | Em caso de alteração manual externa, conciliar `robo/saida/` com `sistema/registros/` antes de rodar novamente. |

## 5. Matriz de viabilidade

Critérios de **1 (baixo)** a **5 (alto)**:

| Etapa | Regras claras | Dados estruturados | Repetitividade | Estabilidade | Viabilidade | Decisão |
|---|:---:|:---:|:---:|:---:|:---:|---|
| Validação de lotes CSV | 5 | 5 | 5 | 5 | **Alta** | Automatizar |
| Coleta de catálogo web | 5 | 4 | 4 | 4 | **Alta** | Automatizar |
| Extração de faturas PDF + câmbio | 4 | 3 | 5 | 4 | **Alta** | Automatizar (com aba `anomalias`) |
| Lançamento no ERP via API | 5 | 5 | 5 | 4 | **Alta** | Automatizar |
| Aprovação no portal web | 4 | 4 | 4 | 4 | **Alta** | Automatizar (acima da alçada vai para humano) |
| Lançamento no ERP Desktop | 5 | 4 | 4 | 2 | **Média** | Automatizar com `FAILSAFE` e evidências |
| Envio de relatório por e-mail | 5 | 5 | 5 | 5 | **Alta** | Automatizar |

O processo tem **alta viabilidade** para RPA por ser repetitivo e baseado em regras claras. O ponto mais sensível é o ERP Desktop por depender de foco de janela e interface gráfica — risco reduzido com `FAILSAFE`, filtro de janela, idempotência e prints de evidência.

## 6. Entradas, sistemas e saídas

- **Entradas:** `dados/fornecedores.xlsx`, `dados/lotes/*.csv`, `dados/faturas/*.pdf` e `robo/.env`.
- **Sistemas:** `sistema/servidor.py` (Portal, Catálogo, API de Cotações, API do ERP e SMTP) e `sistema/erp_desktop.py`.
- **Saídas (`robo/saida/`):** `lote_resultado.csv`, `catalogo.csv`, `relatorio_faturas.xlsx`, `lancamentos_erp.csv`, `portal_aprovacoes.csv`, `portal_pendencias.csv`, `desktop_resultado.csv`, `evidencias/*.png` e `logs/robo.log` (fora do Git).