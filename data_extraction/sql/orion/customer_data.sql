-- Placeholder ORION -> EY customer_data extraction template.
-- NOT production SQL. Source tables/views and joins require client IT confirmation.
-- Contract: output aliases must match EY target columns in target_schema.py.
-- TODO: Confirm ORION customer master source tables/views and field mappings.
SELECT
    CAST(NULL AS VARCHAR2(50))  AS customer_code,
    CAST(NULL AS VARCHAR2(50))  AS phone_number,
    CAST(NULL AS DATE)          AS creation_date,
    CAST(NULL AS VARCHAR2(100)) AS identification_number,
    CAST(NULL AS VARCHAR2(255)) AS customer_name,
    CAST(NULL AS VARCHAR2(500)) AS customer_address,
    CAST(NULL AS NUMBER)        AS age,
    CAST(NULL AS DATE)          AS deceased_date,
    CAST(NULL AS NUMBER(1))     AS dormant
FROM dual
WHERE 1 = 0

