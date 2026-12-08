-- severity: error
-- layer: gold
-- description: Itens do mart de política iguais aos da Silver
SELECT ABS(
    (SELECT COUNT(*) FROM silver_travel.fact_booking_items WHERE status = 'CONFIRMED')
    - COALESCE((SELECT SUM(items) FROM gold_analytics.mart_policy_compliance), 0)) AS violations,
  'diferença em quantidade de itens' AS detail;
