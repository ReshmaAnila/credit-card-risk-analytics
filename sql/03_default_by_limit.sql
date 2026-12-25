-- Does the bank already give riskier clients lower limits?
WITH bands AS (
    SELECT *, NTILE(5) OVER (ORDER BY credit_limit, client_id) AS band FROM clients
)
SELECT band AS limit_band, MIN(credit_limit) AS lowest_limit, MAX(credit_limit) AS highest_limit,
       COUNT(*) AS clients, ROUND(100.0 * AVG(defaulted), 1) AS default_rate_pct
FROM bands
GROUP BY band
ORDER BY band;
