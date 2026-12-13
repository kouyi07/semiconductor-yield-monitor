import sqlite3
import pandas as pd

conn = sqlite3.connect("data/secom.db")

# All weeks, plus a total
weekly = pd.read_sql(open("sql/01_weekly_fail_rate.sql").read(), conn)
print(weekly)
print("Total runs:", weekly["n_runs"].sum())

# Outlier count per sensor
out = pd.read_sql(open("sql/04_outliers.sql").read(), conn)
print(out.groupby("sensor_id").size().sort_values(ascending=False))

# Where do s156's outliers sit in time?
print(out[out["sensor_id"] == "s156"]["run_id"].describe())
conn.close()