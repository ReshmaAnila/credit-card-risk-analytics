-- How quickly does risk rise once a client is late?
SELECT CASE WHEN m.months_late = 0 THEN 'Not late'
            WHEN m.months_late = 1 THEN '1 month late'
            WHEN m.months_late = 2 THEN '2 months late'
            ELSE '3+ months late' END AS status_in_september,
       COUNT(*) AS clients,
       ROUND(100.0 * COUNT(*) / SUM(COUNT(*)) OVER (), 1) AS share_of_clients_pct,
       ROUND(100.0 * AVG(c.defaulted), 1) AS default_rate_pct,
       ROUND(100.0 * SUM(c.defaulted) / SUM(SUM(c.defaulted)) OVER (), 1) AS share_of_defaults_pct
FROM clients c
JOIN monthly_accounts m ON m.client_id = c.client_id AND m.month = 9
GROUP BY status_in_september
ORDER BY MIN(m.months_late);
