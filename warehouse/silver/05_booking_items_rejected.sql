-- Quarentena: nada é descartado em silêncio.
CREATE OR REPLACE TABLE silver_travel.booking_items_rejected AS
SELECT
  booking_item_id,
  booking_id,
  rejection_reason,
  paid_amount,
  requested_at,
  travel_date,
  ingested_at
FROM silver_travel.stg_booking_items
WHERE rejection_reason IS NOT NULL;
