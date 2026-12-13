-- Rolling fail rate over the last 50 runs (window function)
SELECT run_id,
       run_time,
       AVG(is_fail) OVER (
           ORDER BY run_time
           ROWS BETWEEN 49 PRECEDING AND CURRENT ROW
       ) AS rolling_fail_rate
FROM runs
ORDER BY run_time;