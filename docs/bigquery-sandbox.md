# ☁️ Validação no BigQuery Sandbox

[⬅ voltar ao README](../README.md)

O mesmo SQL do modo local roda no BigQuery Sandbox (sem cartão e sem conta de faturamento).

## Como reproduzir

1. `python tasks.py bigquery` gera `build/bigquery_sandbox.sql` e `build/bigquery_expected.csv`.
2. Em um projeto **sem faturamento**, cole o script no editor do BigQuery e execute.
3. Compare a última grade de resultados com o CSV esperado.

## Resultado da validação (01/12/2026, amostra de 150 reservas)

Os 25 valores do BigQuery foram iguais aos do DuckDB.

| Métrica | DuckDB | BigQuery |
| --- | ---: | ---: |
| bronze_items | 256 | 256 |
| silver_items | 251 | 251 |
| silver_rejected | 2 | 2 |
| silver_nps | 41 | 41 |
| gold_paid_cents | 20783290 | 20783290 |
| gold_realized_cents | 3276543 | 3276543 |
| gold_missed_cents | 1570069 | 1570069 |
| gold_out_of_policy | 23 | 23 |
| gold_savings_rows | 191 | 191 |
| gold_compliance_rows | 144 | 144 |
| gold_nps_rows | 38 | 38 |
| gold_promoters | 24 | 24 |
| bronze_duplicate_items | 3 | 3 |
| silver_rejected_items | 2 | 2 |
| silver_unclassified_reason | 3 | 3 |
| demais 10 checks | 0 | 0 |

O cenário de atraso de ingestão foi exercitado somente no modo local.

## O que muda em relação ao modo local

| Tema | Local (DuckDB) | BigQuery Sandbox |
| --- | --- | --- |
| Dialeto | SQL BigQuery traduzido com `sqlglot` | SQL BigQuery sem tradução |
| Carga da Bronze | `INSERT` incremental com marca d'água | `CREATE OR REPLACE TABLE AS SELECT` de um array literal (carga completa) |
| Histórico de QA | `INSERT` | tabela recriada com `UNION ALL`, pois o Sandbox não permite DML |
| Streaming | não usado | indisponível |
| Retenção | arquivo local | tabelas e partições expiram em 60 dias |
| Cotas | nenhuma | 10 GiB de armazenamento e 1 TiB de consulta por mês |
| Particionamento | não se aplica | não usado na demonstração |

Em produção com faturamento, a Bronze seria particionada por data de ingestão e carregada de
forma incremental. Isso não foi testado aqui.
