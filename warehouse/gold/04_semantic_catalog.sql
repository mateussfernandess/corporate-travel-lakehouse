-- Catálogo semântico para BI e agentes de IA (NL2SQL).
CREATE OR REPLACE TABLE gold_analytics.semantic_catalog AS
SELECT 'mart_savings_overview' AS table_name, 'paid_amount' AS column_name,
  'Valor pago em itens confirmados' AS description, 'gasto, despesa, spend' AS synonyms,
  'SUM' AS aggregation
UNION ALL SELECT 'mart_savings_overview', 'realized_savings_amount',
  'Tarifa de referência menos valor pago', 'economia, saving', 'SUM'
UNION ALL SELECT 'mart_savings_overview', 'missed_savings_amount',
  'Valor pago acima da menor tarifa disponível', 'economia perdida, missed savings', 'SUM'
UNION ALL SELECT 'mart_savings_overview', 'lowest_fare_adoption_rate',
  'Fração dos itens comprados pela menor tarifa', 'adoção', 'WEIGHTED_AVG(items)'
UNION ALL SELECT 'mart_policy_compliance', 'out_of_policy_items',
  'Itens confirmados fora da política', 'violações, fora de política', 'SUM'
UNION ALL SELECT 'mart_policy_compliance', 'policy_violation_category',
  'Categoria normalizada a partir do texto livre', 'motivo da violação', 'GROUP BY'
UNION ALL SELECT 'mart_traveler_nps', 'nps_score',
  'Percentual de promotores menos percentual de detratores', 'NPS, satisfação',
  'RECOMPUTE(promoters, detractors, responses)';
