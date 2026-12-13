# Semiconductor Yield Monitor

SQL + SPC + DOE analysis of the UCI SECOM semiconductor dataset, with an
interactive Plotly Dash dashboard. This is a learning project on public data,
not real fab experience.

![Yield overview](docs/yield_overview.png)

## What it does
Practises a yield/process-analytics workflow: find sensors associated with
failures, monitor process stability, and analyse a designed experiment.

## Data
SECOM (McCann & Johnston, 2008, UCI Machine Learning Repository): 1,567
production runs, 590 anonymised sensors, 104 fails (6.6%), 19 Jul to 17 Oct 2008.
A "fail" is a pass/fail result from in-house line testing, so I call it
"test fail rate". Timestamps are test times.

30 sensors were loaded into SQLite, chosen by low missing-value rate (<2%) and
more than 20 distinct values, not by correlation with failure.

## What's inside
- `sql/`: 4 queries (weekly fail rate, rolling fail rate, sensor ranking, 3σ outliers)
  using CTEs, window functions and conditional aggregation
- `app/spc.py`: individuals control chart, 2 run rules, Cpk
- `app/doe.py`: simulated 2^3 factorial DOE with ANOVA
- `app/app.py`: Dash dashboard (3 tabs)
- `src/`: loading and checking scripts

## Findings
**Fail rate over time.** Weekly test fail rate was 9.5-23% in weeks 28-33
(14 Jul to 24 Aug), 1.5-4.2% in weeks 34-38 (25 Aug to 28 Sep), with a bump to 8.9% 
in week 39 (29 Sep to 5 Oct), then 5.8% and 1.1% in the last two weeks. The first two 
weeks have only 13 and 21 runs, so those percentages are noisy. The data cannot say 
why the rate fell overall.

**Sensor ranking.** Sensors were ranked by the squared difference between
failed-run and passed-run means, divided by variance. Scores are weak (max 0.071).
s249 and s387 rank first, but both are exactly zero in 98.6% of runs (22
non-zero readings each), so their rank rests on a handful of readings. Among
the runs flagged as spikes, 3 of 16 (s249) and 3 of 17 (s387) failed, versus
6.6% overall: suggestive only. I did not check whether they spike on the same
runs. The top continuous sensor is s115 (score 0.031). These are associations,
not causes, and time is a possible confounder because failures cluster early.

**SPC** (baseline = first 300 runs, sigma from average moving range):
- s115: stable. Weekly means 739-766 with no trend; 21 of 1,567 readings
  (1.3%) beyond 3σ, on both sides.
- s88: a small downward shift after the baseline (about 8 units, roughly 0.17σ)
  and somewhat wider spread; 27 of 28 flagged points are below the lower limit.
  Its ranking as a detractor may partly reflect time: failures cluster early, when s88
  was slightly higher. I did not test this.
- s249 / s387: mostly zeros with rare spikes, so a standard control chart fits poorly.
- Cpk uses assumed spec limits (baseline mean ± 4σ): s115 1.27, s88 1.14.
  This is not a real capability result.

![SPC chart for s115](docs/spc_115.png)
 
**Simulated DOE (demonstration only, not real process data).** 2^3 full
factorial, 3 replicates, made-up etch process. ANOVA: Temperature, Pressure and
Temperature x Pressure significant (all p < 0.001); Flow and other interactions
not significant (p > 0.17). The interaction means pressure helps mainly at high
temperature, so I interpret the interaction first. Because I generated the data
from a known formula, this only checks that the analysis recovers the effects
I built in.

![Simulated DOE: main effects and interaction plots](docs/doe_simulated.png)

![Simulated DOE: ANOVA table](docs/doe_simulated2.png)

## Limitations and checks
- 2008 data from one anonymised process; sensors have no physical meaning.
  No DRAM/NAND or fab-process knowledge is claimed.
- Spec limits are assumed; the DOE is simulated.
- My sensor filter (distinct values > 20) was too weak: near-constant sensors
  s249 and s387 passed it. A better rule would limit the share of the most
  common value.
- An early version of the outlier query flagged far too many readings. I found
  this by cross-checking against pandas and rewrote it (variance computed from
  deviations around the mean). The rewritten counts matched pandas exactly for
  the four sensors I checked, and the sensor-ranking scores matched pandas for all top 10.

## Run it
```bash
pip install -r requirements.txt
python app/app.py
```
Open http://127.0.0.1:8050. To rebuild the database, download SECOM from UCI into
`data/` and run `python src/01_load_to_sql.py`.

## Data citation
McCann, M. & Johnston, A. (2008). SECOM [Dataset]. UCI Machine Learning Repository. https://doi.org/10.24432/C54305.