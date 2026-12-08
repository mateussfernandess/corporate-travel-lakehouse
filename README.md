# corporate-travel-lakehouse

Lakehouse de viagens corporativas em camadas **Bronze, Silver e Gold**, com testes de qualidade,
rotina diária de verificação e API analítica. A empresa (*VoyageFlow*), o sistema de origem
(*TravelCore OBT*) e **todos os dados são fictícios**.

> *Portfolio project: a medallion lakehouse for corporate travel with SQL data quality checks,
> running locally on DuckDB and validated on the BigQuery Sandbox. All data is synthetic.*

## Rodar do zero

Requer Python 3.11 ou superior. Não precisa de conta em nuvem.

```bash
python tasks.py setup   # cria .venv e instala dependências
python tasks.py demo    # gera, ingere, transforma e valida
python tasks.py test
```

Com `make` instalado, `make demo` faz o mesmo. Com Docker: `docker compose up --build` roda a
demonstração e sobe a API em `http://127.0.0.1:8000/docs`.

## O que a demonstração prova

| Falha proposital | Quem detecta | Efeito |
| --- | --- | --- |
| Itens reenviados (duplicatas) | `bronze_duplicate_items` | Silver deduplica; aviso |
| Valores negativos e datas invertidas | `silver_rejected_items` | quarentena; aviso |
| Motivo de política não classificável | `silver_unclassified_reason` | categoria `unclassified`; aviso |
| Ingestão atrasada, sem erro aparente | `freshness_booking_items` | falha bloqueante |

No cenário saudável, com a seed padrão: 66 duplicatas, 33 itens inválidos e 38 motivos sem
categoria, detectados nas quantidades exatas. No cenário atrasado, só a recência falha.

## Estrutura

| Pasta | Conteúdo |
| --- | --- |
| `data_generator/` | dados sintéticos determinísticos, com falhas injetadas e contadas |
| `ingestion/` | carga incremental e idempotente na Bronze |
| `warehouse/` | SQL Silver e Gold (dialeto BigQuery) e motor local |
| `qa/` | checks em SQL, executor, histórico e `daily_healthcheck.py` |
| `api/` | FastAPI somente leitura sobre a Gold |
| `scripts/` | demonstração e script para o BigQuery Sandbox |
| `docs/` | [arquitetura](docs/architecture.md), [dicionário](docs/data-dictionary.md), [rotina](docs/operations-runbook.md), [BigQuery](docs/bigquery-sandbox.md), [segurança](docs/security.md), [estudos de caso](docs/case-studies/) |
| `infra/terraform/` | esboço nunca aplicado |

## API

```bash
export API_KEY=escolha-uma-chave      # PowerShell: $env:API_KEY = "escolha-uma-chave"
python tasks.py api
curl -H "X-API-Key: $API_KEY" "http://127.0.0.1:8000/v1/analytics/savings?limit=5"
```

Rotas: `/health`, `/ready`, `/v1/analytics/savings`, `/v1/analytics/policy-compliance`,
`/v1/analytics/nps`, `/v1/ops/qa-status`.

## Licença

[MIT](LICENSE)
