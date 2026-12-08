-- Fato de itens válidos. Granularidade: 1 linha por booking_item_id.
-- Fórmulas (somente itens confirmados):
--   economia realizada = tarifa de referência - valor pago
--   economia perdida   = valor pago - menor tarifa disponível
CREATE OR REPLACE TABLE silver_travel.fact_booking_items AS
SELECT
  booking_item_id,
  booking_id,
  company_id,
  traveler_id,
  service_type,
  status,
  requested_at,
  travel_date,
  advance_days,
  paid_amount,
  lowest_fare_amount,
  reference_fare_amount,
  IF(status = 'CONFIRMED', GREATEST(reference_fare_amount - paid_amount, 0), 0)
    AS realized_savings_amount,
  IF(status = 'CONFIRMED', GREATEST(paid_amount - lowest_fare_amount, 0), 0)
    AS missed_savings_amount,
  is_out_of_policy,
  policy_violation_reason_raw,
  policy_violation_category,
  ingested_at
FROM silver_travel.stg_booking_items
WHERE rejection_reason IS NULL;
