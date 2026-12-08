-- severity: warn
-- layer: gold
-- description: Respostas cuja reserva não tem item válido
SELECT COUNT(*) AS violations, 'ficam fora do mart de NPS' AS detail
FROM silver_travel.fact_nps
WHERE booking_id NOT IN (
  SELECT booking_id FROM silver_travel.fact_booking_items WHERE booking_id IS NOT NULL);
