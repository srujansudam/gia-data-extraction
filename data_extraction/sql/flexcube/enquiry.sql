-- Placeholder Flexcube -> EY enquiry extraction template.
-- NOT production SQL. Audit/enquiry log source tables require confirmation.
SELECT
    CAST(NULL AS VARCHAR2(50))   AS user_code,
    CAST(NULL AS VARCHAR2(50))   AS function_id,
    CAST(NULL AS DATE)           AS start_time,
    CAST(NULL AS DATE)           AS action_time,
    CAST(NULL AS VARCHAR2(50))   AS terminal_id,
    CAST(NULL AS VARCHAR2(50))   AS branch_code,
    CAST(NULL AS VARCHAR2(1000)) AS description,
    CAST(NULL AS VARCHAR2(50))   AS action,
    CAST(NULL AS VARCHAR2(1000)) AS pkvals,
    CAST(NULL AS VARCHAR2(1000)) AS breadcrumbs,
    CAST(NULL AS VARCHAR2(1000)) AS error_msg
FROM dual
WHERE 1 = 0

