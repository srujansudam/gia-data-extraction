-- Placeholder Flexcube dormant_account extraction template.
-- dormant_account is a snapshot/history table. Use date as snapshot date.
SELECT
    CAST(NULL AS VARCHAR2(50)) AS account_number,
    CAST(NULL AS DATE) AS date,
    CAST(NULL AS NUMBER(1)) AS dormant
FROM dual
WHERE 1 = 0

