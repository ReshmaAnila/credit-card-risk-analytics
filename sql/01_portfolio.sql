-- What does the portfolio look like in September, and how much of it goes bad?
-- Credit balances (negative bills) are money owed to the client, so they count as zero exposure.
SELECT COUNT(*) AS clients,
       SUM(c.credit_limit) AS total_limit,
       SUM(GREATEST(m.bill, 0)) AS total_balance,
       ROUND(100.0 * SUM(GREATEST(m.bill, 0)) / SUM(c.credit_limit), 1) AS utilisation_pct,
       ROUND(100.0 * AVG(c.defaulted), 1) AS default_rate_pct,
       ROUND(100.0 * SUM(GREATEST(m.bill, 0)) FILTER (WHERE c.defaulted = 1)
             / SUM(GREATEST(m.bill, 0)), 1) AS balance_defaulting_pct
FROM clients c
JOIN monthly_accounts m ON m.client_id = c.client_id AND m.month = 9;
