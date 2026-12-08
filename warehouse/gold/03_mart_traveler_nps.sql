-- Granularidade: mês da resposta x empresa x serviço principal da reserva.
-- Anti-fanout: uma reserva tem vários itens, então os itens são reduzidos a
-- 1 linha por reserva ANTES do join com as respostas.
CREATE OR REPLACE TABLE gold_analytics.mart_traveler_nps AS
WITH booking AS (
  SELECT booking_id, company_id, service_type AS main_service_type
  FROM silver_travel.fact_booking_items
  WHERE TRUE
  QUALIFY ROW_NUMBER() OVER (
    PARTITION BY booking_id ORDER BY paid_amount DESC, booking_item_id) = 1
)
SELECT
  CAST(DATE_TRUNC(CAST(n.responded_at AS DATE), MONTH) AS DATE) AS response_month,
  b.company_id,
  c.company_name,
  b.main_service_type,
  COUNT(*) AS responses,
  COUNTIF(n.nps_group = 'promoter') AS promoters,
  COUNTIF(n.nps_group = 'passive') AS passives,
  COUNTIF(n.nps_group = 'detractor') AS detractors,
  ROUND(100 * SAFE_DIVIDE(
    COUNTIF(n.nps_group = 'promoter') - COUNTIF(n.nps_group = 'detractor'), COUNT(*)), 1)
    AS nps_score
FROM silver_travel.fact_nps AS n
JOIN booking AS b ON b.booking_id = n.booking_id
JOIN silver_travel.dim_companies AS c ON c.company_id = b.company_id
GROUP BY response_month, b.company_id, c.company_name, b.main_service_type;
