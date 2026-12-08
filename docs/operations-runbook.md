# ☕ Rotina diária

[⬅ voltar ao README](../README.md)

## Abertura

```
python tasks.py healthcheck --mode open
```

## Fechamento

```
python tasks.py healthcheck --mode close
```

O fechamento mostra a variação de violações desde a última abertura. Os relatórios vão para
`reports/`. Na base de demonstração use `--as-of 2026-01-31T12:00:00Z`; sem isso o check de
recência falha, porque os dados sintéticos terminam nessa data.

Código de saída: `0` sem falha bloqueante, `1` com falha, `2` base inexistente.

## Triagem

| Check | Primeiro passo |
| --- | --- |
| `freshness_booking_items` | Conferir quantas linhas a última carga gravou, não apenas o status HTTP. Depois verificar rede e permissões de saída. |
| `silver_unique_*`, `gold_grain_unique` | Procurar join 1:N sem pré-agregação. |
| `reconciliation_*` | Comparar totais camada a camada, começando pela Bronze. |
| `silver_completeness` | Ver regras de rejeição em `03_stg_booking_items.sql`. |
| `silver_rejected_items` (aviso) | Agrupar a quarentena por `rejection_reason` e avisar a origem. |
| `silver_unclassified_reason` (aviso) | Listar textos sem categoria e ampliar as regras, com teste. |
