-- Granularidade: mês da viagem x empresa x tipo de serviço (apenas itens confirmados).
CREATE OR REPLACE TABLE gold_analytics.mart_savings_overview AS
SELECT
  CAST(DATE_TRUNC(f.travel_date, MONTH) AS DATE) AS travel_month,
  f.company_id,
  c.company_name,
  f.service_type,
  COUNT(*) AS items,
  COUNT(DISTINCT f.booking_id) AS bookings,
  SUM(f.paid_amount) AS paid_amount,
  SUM(f.realized_savings_amount) AS realized_savings_amount,
  SUM(f.missed_savings_amount) AS missed_savings_amount,
  ROUND(SAFE_DIVIDE(COUNTIF(f.paid_amount <= f.lowest_fare_amount), COUNT(*)), 4)
    AS lowest_fare_adoption_rate
FROM silver_travel.fact_booking_items AS f
JOIN silver_travel.dim_companies AS c ON c.company_id = f.company_id
WHERE f.status = 'CONFIRMED'
GROUP BY travel_month, f.company_id, c.company_name, f.service_type;
