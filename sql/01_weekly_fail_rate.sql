-- Weekly run count and  fail rate
WITH weekly AS (
    SELECT strftime('%Y-%W', run_time) AS week,
           COUNT(*)                    AS n_runs,
           SUM(is_fail)                AS n_fail
    FROM runs
    GROUP BY week                                     
)
SELECT week, n_runs, n_fail,
       ROUND(100.0 * n_fail / n_runs, 2) AS fail_pct
FROM weekly
ORDER BY week;