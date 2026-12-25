-- Data quality check: is lateness coded the same way every month? (It is not.)
SELECT month,
       COUNT(*) FILTER (WHERE months_late = 1) AS one_month_late,
       COUNT(*) FILTER (WHERE months_late = 2) AS two_months_late,
       COUNT(*) FILTER (WHERE months_late >= 3) AS three_plus_months_late
FROM monthly_accounts
GROUP BY month
ORDER BY month;
