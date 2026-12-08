-- Dimensão de viajantes sintéticos. Granularidade: 1 linha por traveler_id.
CREATE OR REPLACE TABLE silver_travel.dim_travelers AS
SELECT
  TRIM(traveler_id) AS traveler_id,
  TRIM(company_id) AS company_id,
  TRIM(full_name) AS full_name,
  LOWER(TRIM(email)) AS email,
  UPPER(TRIM(cost_center)) AS cost_center
FROM bronze_travel.raw_travelers
WHERE TRUE
QUALIFY ROW_NUMBER() OVER (PARTITION BY TRIM(traveler_id) ORDER BY full_name) = 1;
