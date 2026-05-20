-- Placeholder Flexcube -> EY credit_cards extraction template.
-- NOT production SQL. Credit-card source tables and user/customer mapping require confirmation.
SELECT
    CAST(NULL AS VARCHAR2(100)) AS transaction_reference,
    CAST(NULL AS VARCHAR2(50))  AS user_code,
    CAST(NULL AS DATE)          AS date,
    CAST(NULL AS VARCHAR2(50))  AS customer_code,
    CAST(NULL AS NUMBER)        AS branch_code,
    CAST(NULL AS NUMBER)        AS amount,
    CAST(NULL AS VARCHAR2(50))  AS credit_card_number
FROM dual
WHERE 1 = 0

