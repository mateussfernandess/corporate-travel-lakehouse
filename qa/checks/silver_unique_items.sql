-- severity: error
-- layer: silver
-- description: booking_item_id único na fato
SELECT COUNT(*) - COUNT(DISTINCT booking_item_id) AS violations, 'linhas duplicadas' AS detail
FROM silver_travel.fact_booking_items;
