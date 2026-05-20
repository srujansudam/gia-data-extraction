-- Placeholder ORION -> EY eom_book_balance extraction template.
-- NOT production SQL. EOM balance source and date derivation require confirmation.
SELECT
    CAST(NULL AS DATE)          AS eom_date,
    CAST(NULL AS VARCHAR2(50))  AS customer_code,
    CAST(NULL AS VARCHAR2(50))  AS account_number,
    CAST(NULL AS VARCHAR2(255)) AS product_lvl_7,
    CAST(NULL AS NUMBER)        AS book_balance
FROM dual
WHERE 1 = 0

