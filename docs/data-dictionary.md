# 📖 Dicionário de dados

[⬅ voltar ao README](../README.md)

Todos os dados são sintéticos.

## Silver (`silver_travel`)

| Tabela | Granularidade | Colunas principais |
| --- | --- | --- |
| `dim_companies` | empresa | `company_id`, `company_name`, `domain` |
| `dim_travelers` | viajante | `traveler_id`, `company_id`, `cost_center` |
| `fact_booking_items` | item de reserva | valores, datas, `policy_violation_category` |
| `booking_items_rejected` | item rejeitado | `rejection_reason` |
| `fact_nps` | resposta | `score`, `nps_group`, `channel` |
| `qa_check_history` | check por execução | `status`, `violations` |

## Gold (`gold_analytics`)

| Tabela | Granularidade |
| --- | --- |
| `mart_savings_overview` | mês da viagem, empresa, tipo de serviço |
| `mart_policy_compliance` | mês, empresa, centro de custo, categoria |
| `mart_traveler_nps` | mês da resposta, empresa, serviço principal |
| `semantic_catalog` | coluna descrita (descrição, sinônimos, agregação) |

## Métricas

| Métrica | Fórmula (itens confirmados) | Como agregar |
| --- | --- | --- |
| Economia realizada | máx(tarifa de referência − pago, 0) | soma |
| Economia perdida | máx(pago − menor tarifa, 0) | soma |
| Adoção da menor tarifa | itens pagos pela menor tarifa ÷ itens | média ponderada por `items` |
| NPS | 100 × (promotores − detratores) ÷ respostas | recalcular pelas contagens |

## Categorias de política

`in_policy`, `advance_booking`, `rate_cap_exceeded`, `non_preferred_supplier`, `cabin_class`,
`unclassified`.
