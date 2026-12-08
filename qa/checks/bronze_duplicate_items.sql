-- severity: warn
-- layer: bronze
-- description: Itens reenviados na Bronze (a Silver deduplica)
SELECT COUNT(*) - COUNT(DISTINCT booking_item_id) AS violations,
  'linhas excedentes por booking_item_id' AS detail
FROM bronze_travel.raw_booking_items;
