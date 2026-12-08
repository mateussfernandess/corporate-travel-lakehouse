-- Granularidade: mês x empresa x centro de custo x categoria de política.
-- Inclui 'in_policy' para que as taxas sejam calculadas sem novo join.
CREATE OR REPLACE TABLE gold_analytics.mart_policy_compliance AS
SELECT
  CAST(DATE_TRUNC(f.travel_date, MONTH) AS DATE) AS travel_month,
  f.company_id,
  c.company_name,
  t.cost_center,
  f.policy_violation_category,
  COUNT(*) AS items,
  COUNTIF(f.is_out_of_policy) AS out_of_policy_items,
  SUM(f.paid_amount) AS paid_amount
FROM silver_travel.fact_booking_items AS f
JOIN silver_travel.dim_companies AS c ON c.company_id = f.company_id
JOIN silver_travel.dim_travelers AS t ON t.traveler_id = f.traveler_id
WHERE f.status = 'CONFIRMED'
GROUP BY travel_month, f.company_id, c.company_name, t.cost_center, f.policy_violation_category;
