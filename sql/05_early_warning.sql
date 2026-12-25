-- Among clients who are NOT late in September, who is still risky?
-- Looks at how often they were late in the previous five months.
WITH history AS (
    SELECT client_id,
           MAX(months_late) FILTER (WHERE month = 9) AS late_now,
           COUNT(*) FILTER (WHERE month < 9 AND months_late > 0) AS late_months_before
    FROM monthly_accounts
    GROUP BY client_id
)
SELECT CASE WHEN late_months_before = 0 THEN 'Never late'
            WHEN late_months_before = 1 THEN 'Late once'
            ELSE 'Late 2+ times' END AS april_to_august,
       COUNT(*) AS clients,
       ROUND(100.0 * AVG(c.defaulted), 1) AS default_rate_pct
FROM history h
JOIN clients c USING (client_id)
WHERE late_now = 0
GROUP BY april_to_august
ORDER BY MIN(late_months_before);
