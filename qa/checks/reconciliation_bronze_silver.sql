-- severity: error
-- layer: silver
-- description: Todo item da Bronze está na fato ou na quarentena
SELECT ABS(
    (SELECT COUNT(DISTINCT booking_item_id) FROM bronze_travel.raw_booking_items)
    - (SELECT COUNT(*) FROM silver_travel.fact_booking_items)
    - (SELECT COUNT(*) FROM silver_travel.booking_items_rejected)) AS violations,
  'diferença em quantidade de itens' AS detail;
