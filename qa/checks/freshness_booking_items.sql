-- severity: error
-- layer: bronze
-- description: Última carga de itens dentro do SLA de recência
SELECT
  IF(MAX(SAFE_CAST(ingested_at AS TIMESTAMP)) IS NULL
     OR TIMESTAMP_DIFF(TIMESTAMP '{{as_of}}', MAX(SAFE_CAST(ingested_at AS TIMESTAMP)), HOUR)
        > {{freshness_sla_hours}}, 1, 0) AS violations,
  CONCAT('última carga: ',
    COALESCE(CAST(MAX(SAFE_CAST(ingested_at AS TIMESTAMP)) AS STRING), 'nenhuma')) AS detail
FROM bronze_travel.raw_booking_items;
