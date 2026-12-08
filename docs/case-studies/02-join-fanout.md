# 🧨 Estudo de caso: multiplicação de linhas (fanout)

[⬅ voltar ao README](../../README.md)

**Problema.** Uma reserva tem vários itens. Juntar respostas de NPS direto aos itens repete cada
resposta uma vez por item e distorce o indicador.

```sql
-- Errado: 1 resposta vira N linhas
SELECT COUNT(*) FROM silver_travel.fact_nps AS n
JOIN silver_travel.fact_booking_items AS f USING (booking_id);
```

**Solução.** Reduzir os itens a uma linha por reserva antes do join (o serviço de maior valor),
como em `warehouse/gold/03_mart_traveler_nps.sql`.

**Proteção.** `reconciliation_nps_responses` e `gold_grain_unique` bloqueiam a regressão; o teste
`test_naive_join_causes_fanout_and_mart_does_not` mostra os dois lados.
