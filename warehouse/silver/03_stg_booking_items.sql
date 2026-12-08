-- Tipagem, deduplicação, normalização de política e motivo de rejeição.
-- A versão mais recente de cada item vence; só depois ela é validada.
CREATE OR REPLACE TABLE silver_travel.stg_booking_items AS
WITH latest AS (
  SELECT *
  FROM bronze_travel.raw_booking_items
  WHERE TRUE
  QUALIFY ROW_NUMBER() OVER (
    PARTITION BY booking_item_id
    ORDER BY source_updated_at DESC, ingested_at DESC
  ) = 1
),
typed AS (
  SELECT
    booking_item_id,
    booking_id,
    company_id,
    traveler_id,
    UPPER(service_type) AS service_type,
    UPPER(status) AS status,
    SAFE_CAST(requested_at AS TIMESTAMP) AS requested_at,
    SAFE_CAST(travel_date AS DATE) AS travel_date,
    SAFE_CAST(paid_amount AS NUMERIC) AS paid_amount,
    SAFE_CAST(lowest_fare_amount AS NUMERIC) AS lowest_fare_amount,
    SAFE_CAST(reference_fare_amount AS NUMERIC) AS reference_fare_amount,
    SAFE_CAST(is_out_of_policy AS BOOL) AS is_out_of_policy,
    policy_violation_reason AS policy_violation_reason_raw,
    LOWER(COALESCE(policy_violation_reason, '')) AS reason_lower,
    SAFE_CAST(ingested_at AS TIMESTAMP) AS ingested_at
  FROM latest
)
SELECT
  t.booking_item_id,
  t.booking_id,
  t.company_id,
  t.traveler_id,
  t.service_type,
  t.status,
  t.requested_at,
  t.travel_date,
  DATE_DIFF(t.travel_date, CAST(t.requested_at AS DATE), DAY) AS advance_days,
  t.paid_amount,
  t.lowest_fare_amount,
  t.reference_fare_amount,
  t.is_out_of_policy,
  t.policy_violation_reason_raw,
  -- Regras avaliadas em ordem: a primeira que casar define a categoria.
  CASE
    WHEN NOT t.is_out_of_policy THEN 'in_policy'
    WHEN REGEXP_CONTAINS(t.reason_lower, r'anteced|late booking') THEN 'advance_booking'
    WHEN REGEXP_CONTAINS(t.reason_lower, r'preferencial|preferred') THEN 'non_preferred_supplier'
    WHEN REGEXP_CONTAINS(t.reason_lower, r'classe|class|cabine') THEN 'cabin_class'
    WHEN REGEXP_CONTAINS(t.reason_lower, r'teto|limite|policy cap') THEN 'rate_cap_exceeded'
    ELSE 'unclassified'
  END AS policy_violation_category,
  t.ingested_at,
  CASE
    WHEN t.paid_amount IS NULL OR t.lowest_fare_amount IS NULL OR t.reference_fare_amount IS NULL
      THEN 'unparseable_amount'
    WHEN t.paid_amount < 0 THEN 'negative_amount'
    WHEN t.requested_at IS NULL OR t.travel_date IS NULL THEN 'unparseable_date'
    WHEN t.travel_date < CAST(t.requested_at AS DATE) THEN 'travel_before_request'
    WHEN t.is_out_of_policy IS NULL THEN 'invalid_policy_flag'
    WHEN COALESCE(t.service_type, '') NOT IN ('AIR', 'HOTEL', 'CAR', 'FEE')
      THEN 'unknown_service_type'
    WHEN COALESCE(t.status, '') NOT IN ('CONFIRMED', 'CANCELLED', 'REFUNDED')
      THEN 'unknown_status'
    WHEN tr.traveler_id IS NULL THEN 'unknown_traveler'
    WHEN c.company_id IS NULL THEN 'unknown_company'
    WHEN t.booking_id IS NULL OR t.booking_item_id IS NULL THEN 'missing_key'
  END AS rejection_reason
FROM typed AS t
LEFT JOIN silver_travel.dim_travelers AS tr ON tr.traveler_id = t.traveler_id
LEFT JOIN silver_travel.dim_companies AS c ON c.company_id = t.company_id;
