-- severity: error
-- layer: silver
-- description: response_id único na fato de NPS
SELECT COUNT(*) - COUNT(DISTINCT response_id) AS violations, 'linhas duplicadas' AS detail
FROM silver_travel.fact_nps;
