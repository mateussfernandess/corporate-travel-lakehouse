-- severity: error
-- layer: gold
-- description: Cada mart respeita sua granularidade
SELECT
  (SELECT COUNT(*) FROM (
     SELECT 1 AS x FROM gold_analytics.mart_savings_overview
     GROUP BY travel_month, company_id, service_type HAVING COUNT(*) > 1) AS a)
  + (SELECT COUNT(*) FROM (
     SELECT 1 AS x FROM gold_analytics.mart_policy_compliance
     GROUP BY travel_month, company_id, cost_center, policy_violation_category
     HAVING COUNT(*) > 1) AS b)
  + (SELECT COUNT(*) FROM (
     SELECT 1 AS x FROM gold_analytics.mart_traveler_nps
     GROUP BY response_month, company_id, main_service_type HAVING COUNT(*) > 1) AS c)
    AS violations,
  'chaves repetidas nos marts' AS detail;
