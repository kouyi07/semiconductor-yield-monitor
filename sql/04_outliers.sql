-- Flag readings more than 3 standard deviations from their sensor's mean.
-- Variance is computed from deviations around the mean (stable), not E[x^2]-E[x]^2.
WITH a AS (
    SELECT sensor_id, run_id, value,
           AVG(value) OVER (PARTITION BY sensor_id) AS mu
    FROM readings
),
b AS (
    SELECT sensor_id, run_id, value, mu,
           AVG((value - mu) * (value - mu)) OVER (PARTITION BY sensor_id) AS var
    FROM a
)
SELECT sensor_id, run_id, ROUND(value, 3) AS value
FROM b
WHERE var > 0
  AND (value - mu) * (value - mu) > 9 * var
ORDER BY sensor_id, run_id;