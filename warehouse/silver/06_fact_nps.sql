-- Respostas de NPS válidas. Granularidade: 1 linha por response_id.
CREATE OR REPLACE TABLE silver_travel.fact_nps AS
WITH typed AS (
  SELECT
    response_id,
    booking_id,
    SAFE_CAST(score AS INT64) AS score,
    LOWER(channel) AS channel,
    NULLIF(TRIM(comment), '') AS comment,
    SAFE_CAST(responded_at AS TIMESTAMP) AS responded_at,
    SAFE_CAST(ingested_at AS TIMESTAMP) AS ingested_at
  FROM bronze_travel.raw_nps_responses
  WHERE TRUE
  QUALIFY ROW_NUMBER() OVER (PARTITION BY response_id ORDER BY ingested_at DESC) = 1
)
SELECT
  response_id,
  booking_id,
  score,
  CASE WHEN score >= 9 THEN 'promoter' WHEN score >= 7 THEN 'passive' ELSE 'detractor' END
    AS nps_group,
  channel,
  comment,
  responded_at,
  ingested_at
FROM typed
WHERE score BETWEEN 0 AND 10;
