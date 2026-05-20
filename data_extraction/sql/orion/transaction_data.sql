-- Placeholder ORION transaction_data extraction template.
SELECT
    CAST(NULL AS VARCHAR2(100)) AS transaction_reference,
    CAST(NULL AS DATE) AS transaction_date_time
FROM dual
WHERE 1 = 0
  AND :from_datetime IS NOT NULL
  AND :to_datetime IS NOT NULL

