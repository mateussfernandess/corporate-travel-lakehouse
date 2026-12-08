-- Dimensão de empresas clientes (fictícias). Granularidade: 1 linha por company_id.
CREATE OR REPLACE TABLE silver_travel.dim_companies AS
SELECT
  TRIM(company_id) AS company_id,
  TRIM(company_name) AS company_name,
  LOWER(TRIM(domain)) AS domain
FROM bronze_travel.raw_companies
WHERE TRUE
QUALIFY ROW_NUMBER() OVER (PARTITION BY TRIM(company_id) ORDER BY company_name) = 1;
