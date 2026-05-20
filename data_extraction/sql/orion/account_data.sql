-- Placeholder ORION -> EY account_data extraction template.
-- NOT production SQL. Source account tables/views require client IT confirmation.
-- Contract: output aliases must match EY target columns in target_schema.py.
SELECT
    CAST(NULL AS VARCHAR2(50)) AS account_number,
    CAST(NULL AS VARCHAR2(3))  AS account_currency,
    CAST(NULL AS VARCHAR2(50)) AS acc_designation,
    CAST(NULL AS VARCHAR2(50)) AS customer_code
FROM dual
WHERE 1 = 0

