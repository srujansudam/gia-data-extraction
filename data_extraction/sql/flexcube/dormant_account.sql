-- Placeholder Flexcube -> EY dormant_account extraction template.
-- NOT production SQL. Dormancy source and snapshot date derivation require confirmation.
-- dormant_account is a history/snapshot target. Do not upsert by account_number alone.
SELECT
    CAST(NULL AS VARCHAR2(50)) AS account_number,
    CAST(NULL AS DATE)         AS date,
    CAST(NULL AS NUMBER(1))    AS dormant
FROM dual
WHERE 1 = 0

