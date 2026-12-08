-- severity: error
-- layer: gold
-- description: Respostas na Gold iguais às da Silver (sem fanout)
SELECT ABS(
    (SELECT COUNT(*) FROM silver_travel.fact_nps AS n
     WHERE n.booking_id IN (SELECT booking_id FROM silver_travel.fact_booking_items))
    - COALESCE((SELECT SUM(responses) FROM gold_analytics.mart_traveler_nps), 0)) AS violations,
  'diferença em quantidade de respostas' AS detail;
