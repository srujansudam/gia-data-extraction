-- Placeholder Flexcube -> EY exchange_rate extraction template.
-- NOT production SQL. FX transaction source and rate fields require confirmation.
SELECT
    CAST(NULL AS NUMBER)        AS transaction_id,
    CAST(NULL AS VARCHAR2(50))  AS customer_code,
    CAST(NULL AS VARCHAR2(3))   AS base_currency,
    CAST(NULL AS VARCHAR2(4))   AS transaction_type,
    CAST(NULL AS VARCHAR2(50))  AS branch,
    CAST(NULL AS NUMBER)        AS amount,
    CAST(NULL AS VARCHAR2(3))   AS transaction_currency,
    CAST(NULL AS NUMBER)        AS exchange_rate,
    CAST(NULL AS NUMBER)        AS middle_rate,
    CAST(NULL AS DATE)          AS transaction_date
FROM dual
WHERE 1 = 0

