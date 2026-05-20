-- Placeholder ORION -> EY transaction_data extraction template.
-- NOT production SQL. Transaction source tables, joins, and incremental date field require confirmation.
-- Contract: output aliases must match EY target columns in target_schema.py.
-- Bind parameters available: :from_datetime, :to_datetime, :run_date.
SELECT
    CAST(NULL AS VARCHAR2(100))  AS transaction_serial_number,
    CAST(NULL AS DATE)           AS first_loan_drawdown_date,
    CAST(NULL AS VARCHAR2(100))  AS transaction_reference,
    CAST(NULL AS VARCHAR2(100))  AS channel_lvl_4,
    CAST(NULL AS DATE)           AS transaction_date_time,
    CAST(NULL AS VARCHAR2(100))  AS cheque_number,
    CAST(NULL AS VARCHAR2(1000)) AS detailed_statement_description,
    CAST(NULL AS VARCHAR2(50))   AS user_code,
    CAST(NULL AS NUMBER)         AS amount,
    CAST(NULL AS VARCHAR2(255))  AS transaction_code_description,
    CAST(NULL AS VARCHAR2(255))  AS transaction_product_description,
    CAST(NULL AS VARCHAR2(50))   AS account_number,
    CAST(NULL AS VARCHAR2(100))  AS initiator_id,
    CAST(NULL AS VARCHAR2(1000)) AS statement_description
FROM dual
WHERE 1 = 0
  AND :from_datetime IS NOT NULL
  AND :to_datetime IS NOT NULL

