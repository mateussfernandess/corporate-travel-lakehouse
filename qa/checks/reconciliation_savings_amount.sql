-- severity: error
-- layer: gold
-- description: Valor pago na Gold igual ao da Silver
SELECT IF(ABS(
    COALESCE((SELECT SUM(paid_amount) FROM silver_travel.fact_booking_items
              WHERE status = 'CONFIRMED'), 0)
    - COALESCE((SELECT SUM(paid_amount) FROM gold_analytics.mart_savings_overview), 0)) > 0.005,
    1, 0) AS violations,
  'soma de paid_amount confirmada' AS detail;
