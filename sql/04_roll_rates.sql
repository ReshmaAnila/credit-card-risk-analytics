-- Roll rates: of clients at each stage of lateness, where are they one month later?
-- April to August only. "1 month late" is almost never used before September
-- (34 records in five months, then 3,688), so September is not comparable.
WITH moves AS (
    SELECT months_late,
           LEAD(months_late) OVER (PARTITION BY client_id ORDER BY month) AS next_late
    FROM monthly_accounts
    WHERE month BETWEEN 4 AND 8
)
SELECT CASE WHEN months_late = 0 THEN 'Not late'
            WHEN months_late = 2 THEN '2 months late'
            ELSE '3+ months late' END AS from_stage,
       COUNT(*) AS client_months,
       ROUND(100.0 * AVG((next_late = 0)::INT), 1) AS not_late_next_month_pct,
       ROUND(100.0 * AVG((next_late > 0 AND next_late <= months_late)::INT), 1) AS late_but_not_worse_pct,
       ROUND(100.0 * AVG((next_late > months_late)::INT), 1) AS worse_pct
FROM moves
WHERE next_late IS NOT NULL AND months_late <> 1
GROUP BY from_stage
ORDER BY MIN(months_late);
