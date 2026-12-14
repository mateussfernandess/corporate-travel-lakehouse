<p align="center">
  <img src="docs/images/hero.jpg" alt="Dados de voos, hotéis e carros passando pelas camadas Bronze, Silver e Gold até um painel" width="100%">
</p>

<h1 align="center">✈️ corporate-travel-lakehouse</h1>

<p align="center">
  <b>O pipeline respondeu "sucesso". Os dados pararam de chegar. Quem avisa?</b><br>
  Um lakehouse de viagens corporativas que desconfia dos próprios dados, e prova isso com testes.
</p>

<p align="center">
  <img alt="Python 3.11+" src="https://img.shields.io/badge/Python-3.11%2B-3776AB?logo=python&logoColor=white">
  <img alt="DuckDB" src="https://img.shields.io/badge/DuckDB-local-FFF000?logo=duckdb&logoColor=black">
  <img alt="BigQuery Sandbox" src="https://img.shields.io/badge/BigQuery-Sandbox-4285F4?logo=googlebigquery&logoColor=white">
  <img alt="FastAPI" src="https://img.shields.io/badge/FastAPI-somente%20leitura-009688?logo=fastapi&logoColor=white">
  <img alt="Dados sintéticos" src="https://img.shields.io/badge/dados-100%25%20sint%C3%A9ticos-8A2BE2">
  <img alt="Licença MIT" src="https://img.shields.io/badge/licen%C3%A7a-MIT-green">
</p>

<p align="center">
  <a href="#-o-problema">Problema</a> ·
  <a href="#-a-solução">Solução</a> ·
  <a href="#-a-prova">Prova</a> ·
  <a href="#-rode-em-3-comandos">Rodar</a> ·

  
  <a href="#-decisões-de-engenharia">Decisões</a> ·
  <a href="#-estudos-de-caso">Casos</a>
</p>

> 🇬🇧 **In short:** a medallion lakehouse for corporate travel with 13 SQL data quality checks and
> deliberately injected failures. Runs locally on DuckDB, SQL written in BigQuery dialect and
> validated on the BigQuery Sandbox. The company, the source system and every row are fictional.

☁️ Versão cloud: [travel-lakehouse-gcp](https://github.com/mateussfernandess/travel-lakehouse-gcp) modela a mesma disciplina para BigQuery + Dataform no GCP. Este aqui roda local, sem conta em nuvem.

---

## 🔥 O problema

Gestão de viagens corporativas precisa responder perguntas simples: *quanto economizamos? quem
compra fora da política? o viajante está satisfeito?* Os dados que respondem a isso costumam
trazer armadilhas:

| Armadilha | Por que dói |
| --- | --- |
| 🤫 **Falha silenciosa** | a origem responde sem erro e não entrega nada; o painel segue "verde" |
| 👯 **Reenvios** | o mesmo item chega duas vezes e o gasto infla |
| 🧨 **Fanout** | um join 1:N repete cada resposta de NPS e distorce o indicador |
| ✍️ **Texto livre** | o motivo da violação de política vem digitado de várias formas, em dois idiomas |
| 🗑️ **Linhas ruins** | valor negativo ou viagem antes do pedido entram na soma sem ninguém ver |

<p align="center">
  <img src="docs/images/silent-failure.jpg" alt="Servidor com luz verde ligado a um duto vazio, com um alarme aceso" width="70%">
</p>

## 🛠 A solução

Três camadas, uma única fonte de SQL e um **controle de qualidade que roda junto com o pipeline**.

```mermaid
flowchart LR
  subgraph origem["🧪 Origem fictícia"]
    G["Gerador sintético<br/>com falhas injetadas"]
  end
  subgraph lake["🏠 Lakehouse"]
    B[("🥉 Bronze<br/>texto, incremental")]
    S[("🥈 Silver<br/>tipada e deduplicada")]
    X[("🚧 Quarentena<br/>com motivo")]
    M[("🥇 Gold<br/>3 marts + catálogo")]
  end
  subgraph consumo["📡 Consumo"]
    A["API FastAPI<br/>somente leitura"]
    R["📋 Relatório diário"]
  end
  Q{{"🔎 13 checks SQL"}}
  H[("Histórico de QA")]
  G --> B --> S --> M --> A
  S --> X
  B -.-> Q
  S -.-> Q
  M -.-> Q
  Q --> H
  H --> A
  Q --> R
```

| Camada | O que acontece |
| --- | --- |
| 🥉 **Bronze** | tudo entra como texto; carga de eventos incremental e idempotente |
| 🥈 **Silver** | tipagem, "última versão vence", validação, normalização do texto de política |
| 🚧 **Quarentena** | item de reserva inválido não some: fica separado, com o motivo |
| 🥇 **Gold** | marts de economia, conformidade e NPS, mais um catálogo semântico com sinônimos para BI e IA |
| 🔎 **QA** | 9 checks bloqueantes e 4 de aviso, com histórico e rotina de abertura e fechamento |

<p align="center">
  <img src="docs/images/quality-gate.jpg" alt="Esteira de inspeção que separa registros defeituosos em quarentena" width="85%">
</p>

## 🎯 A prova

Qualquer um diz que tem qualidade de dados. Aqui o gerador **planta defeitos de propósito, conta
quantos plantou** e a demonstração só passa se o QA encontrar exatamente esses números.

| Defeito plantado (seed padrão) | Plantados | Encontrados | O que acontece |
| --- | ---: | ---: | --- |
| 👯 Itens reenviados | 66 | **66** | Silver deduplica; aviso |
| 🗑️ Valores negativos e datas invertidas | 33 | **33** | quarentena; aviso |
| ✍️ Motivos sem categoria possível | 38 | **38** | `unclassified`; aviso |
| 🤫 Cargas dos últimos 3 dias ausentes | 1 cenário | **1 falha** | só o check de recência bloqueia |

```text
=== Cenário: healthy ===
Bronze: 6684 itens, 1024 respostas de NPS
Recarga (idempotência): 0 itens novos
Falhas injetadas: 66 duplicatas, 33 inválidos, 38 motivos sem categoria
STATUS  CHECK                               VIOLAÇÕES
WARN    bronze_duplicate_items                     66
PASS    freshness_booking_items                     0
PASS    gold_grain_unique                           0
WARN    nps_without_valid_booking                   3
...
```

- ✅ **49 testes automatizados**, incluindo um que reproduz o fanout e mostra que o mart não sofre dele.
- ☁️ **BigQuery Sandbox:** em uma amostra de 150 reservas, os 25 valores comparados foram iguais
  aos do DuckDB ([detalhes e diferenças](docs/bigquery-sandbox.md)).

> Os números acima descrevem **dados sintéticos**. Não são resultado de negócio de nenhuma empresa.

## 🚀 Rode em 3 comandos

Requer Python 3.11 ou superior. Sem conta em nuvem, sem cartão.

```bash
python tasks.py setup   # cria .venv e instala dependências
python tasks.py demo    # gera, ingere, transforma e valida
python tasks.py test
```

Há também `Makefile` (`make demo`) e `docker-compose.yml` (`docker compose up --build`, API em
`http://127.0.0.1:8000/docs`).

### 📡 API

```bash
export API_KEY=escolha-uma-chave      # PowerShell: $env:API_KEY = "escolha-uma-chave"
python tasks.py api
curl -H "X-API-Key: $API_KEY" "http://127.0.0.1:8000/v1/analytics/savings?limit=5"
```

| Rota | Entrega | Chave |
| --- | --- | :---: |
| `/health`, `/ready` | estado do serviço e da base | não |
| `/v1/analytics/savings` | economia realizada e perdida | sim |
| `/v1/analytics/policy-compliance` | itens fora da política por centro de custo | sim |
| `/v1/analytics/nps` | satisfação por mês, empresa e serviço | sim |
| `/v1/ops/qa-status` | resultado da última rodada de QA | sim |

### ☕ Rotina diária

```bash
python tasks.py healthcheck --mode open  --as-of 2026-01-31T12:00:00Z
python tasks.py healthcheck --mode close --as-of 2026-01-31T12:00:00Z
```

O fechamento compara as violações com a abertura e grava um relatório em Markdown
([runbook](docs/operations-runbook.md)).

## 🧠 Decisões de engenharia

| Decisão | Por quê | Preço pago |
| --- | --- | --- |
| 📜 SQL escrito em dialeto BigQuery e traduzido com `sqlglot` | uma só fonte de verdade, local e nuvem | construção nova precisa ser testada nos dois motores |
| 🔤 Bronze toda em texto | erro de tipo não derruba nem perde a carga | a conversão fica para a Silver |
| 🕐 Última versão vence, **depois** valida | correção inválida não ressuscita dado antigo | o item fica na quarentena até a origem corrigir |
| 📏 Medir o dado, não o processo | status de sucesso não garante linha nova | exige definir um SLA (26 h) |
| 🧮 Gold reconstruída por completo | volume pequeno, resultado previsível | não escala assim para grandes volumes |
| 🤷 `unclassified` em vez de adivinhar | categoria forçada vira número errado | alguém precisa revisar o aviso |

Mais contexto em [arquitetura e decisões](docs/architecture.md).

## 📚 Estudos de caso

- 🤫 [Sucesso silencioso na ingestão](docs/case-studies/01-silent-ingestion-freshness.md)
- 🧨 [Multiplicação de linhas (fanout)](docs/case-studies/02-join-fanout.md)
- ✍️ [Motivo de política em texto livre](docs/case-studies/03-policy-text-normalization.md)

## 🗺 Mapa do repositório

| Pasta | Conteúdo |
| --- | --- |
| `data_generator/` | dados sintéticos determinísticos, com falhas injetadas e contadas |
| `ingestion/` | carga na Bronze |
| `warehouse/` | SQL Silver e Gold, e o motor local |
| `qa/` | checks em SQL, executor, histórico e `daily_healthcheck.py` |
| `api/` | FastAPI somente leitura sobre a Gold |
| `scripts/`, `tests/` | demonstração, roteiro do Sandbox e testes |
| `docs/` | [arquitetura](docs/architecture.md), [dicionário](docs/data-dictionary.md), [rotina](docs/operations-runbook.md), [BigQuery](docs/bigquery-sandbox.md), [segurança](docs/security.md) |
| `infra/terraform/` | esboço, nunca aplicado |

## 🚧 O que este projeto ainda não é

- A origem é simulada por arquivos: não há cliente HTTP, retentativa nem paginação.
- Dados com carimbo de ingestão igual ou anterior ao último carregado são ignorados.
- A quarentena cobre itens de reserva; resposta de NPS com nota fora de 0 a 10 é só filtrada.
- O texto de política é classificado por regras, que não cobrem erros de digitação arbitrários.
- O Terraform nunca foi aplicado e o cenário de atraso foi testado apenas no modo local.

## ℹ️ Sobre

Projeto de portfólio. A empresa (*VoyageFlow*), o sistema de origem (*TravelCore OBT*) e **todos
os dados são fictícios**. As ilustrações foram geradas por IA (Google Gemini). Licença
[MIT](LICENSE).
