-- severity: warn
-- layer: silver
-- description: Motivos de política sem categoria
SELECT COUNTIF(rejection_reason IS NULL AND policy_violation_category = 'unclassified')
    AS violations,
  'revisar regras de normalização' AS detail
FROM silver_travel.stg_booking_items;
