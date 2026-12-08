-- severity: error
-- layer: silver
-- description: Campos críticos preenchidos e valores coerentes
SELECT COUNTIF(
    booking_item_id IS NULL OR booking_id IS NULL OR company_id IS NULL OR traveler_id IS NULL
    OR paid_amount IS NULL OR paid_amount < 0 OR travel_date IS NULL
    OR travel_date < CAST(requested_at AS DATE)) AS violations,
  'nulos críticos, valores negativos ou datas invertidas' AS detail
FROM silver_travel.fact_booking_items;
