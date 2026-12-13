import sqlite3
import pandas as pd

#Load raw files
X = pd.read_csv("data/secom.data",sep=r"\s+",header=None)
X.columns = [f"s{i}" for i in range(X.shape[1])]

labels = pd.read_csv("data/secom_labels.data",sep=r"\s+",header=None,
                     names=["label", "timestamp"])
labels["run_time"] = pd.to_datetime(labels["timestamp"],
    format="%d/%m/%Y %H:%M:%S",
)

#Merge, sort by time, assign run_id ---
df = X.join(labels[["label","run_time"]])
df = df.sort_values("run_time").reset_index(drop=True)
df["run_id"] = df.index
df["is_fail"] = (df["label"] == 1).astype(int)

#Pick 30 usable sensors (low missing, not near-constant)
miss = X.isna().mean()
nuniq = X.nunique()
chosen = miss[(miss < 0.02) & (nuniq > 20)].sort_values(kind="stable").index[:30]
print("Chosen sensors:", list(chosen))

#Build two tables
runs = df[["run_id", "run_time", "is_fail"]].copy()
runs["run_time"] = runs["run_time"].dt.strftime("%Y-%m-%d %H:%M:%S")

readings = (df[["run_id", *chosen]]
            .melt(id_vars="run_id", var_name="sensor_id", value_name="value")
            .dropna())

#SQLite
conn =sqlite3.connect("data/secom.db")
runs.to_sql("runs", conn, index=False, if_exists ="replace")
readings.to_sql("readings", conn, index=False, if_exists="replace")
conn.execute("CREATE INDEX IF NOT EXISTS idx_readings ON readings(sensor_id, run_id)")
conn.commit()

print(pd.read_sql("SELECT COUNT(*) AS n_runs, SUM(is_fail) AS n_fail FROM runs", conn))
print(pd.read_sql("SELECT COUNT(*) AS n_readings FROM readings", conn))
conn.close()