-- severity: warn
-- layer: silver
-- description: Itens em quarentena por dado inválido
SELECT COUNT(*) AS violations, 'ver silver_travel.booking_items_rejected' AS detail
FROM silver_travel.booking_items_rejected;
