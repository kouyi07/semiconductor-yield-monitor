-- Rank sensors by how strongly their mean differs between failed and passed runs.
-- SQLite has no STDDEV, so variance is computed as E[X^2] - E[X]^2.
-- Score = (mean_fail - mean_pass)^2 / variance.
WITH stats AS (
    SELECT r.sensor_id,
           AVG(CASE WHEN ru.is_fail = 1 THEN r.value END) AS mean_fail,
           AVG(CASE WHEN ru.is_fail = 0 THEN r.value END) AS mean_pass,
           AVG(r.value)                                   AS mean_all,
           AVG(r.value * r.value)                         AS mean_sq
    FROM readings r
    JOIN runs ru USING (run_id)
    GROUP BY r.sensor_id
),
sensor_variance AS (
    SELECT sensor_id, mean_fail, mean_pass,
           (mean_sq - mean_all * mean_all) AS variance
    FROM stats
)
SELECT sensor_id,
       ROUND(mean_fail, 3) AS mean_fail,
       ROUND(mean_pass, 3) AS mean_pass,
       ROUND((mean_fail - mean_pass) * (mean_fail - mean_pass) / variance, 4) AS score
FROM sensor_variance
WHERE variance > 0
ORDER BY score DESC
LIMIT 10;