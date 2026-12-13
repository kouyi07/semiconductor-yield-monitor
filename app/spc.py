import sqlite3
from pathlib import Path
import numpy as np
import pandas as pd

DB = Path(__file__).resolve().parent.parent / "data" / "secom.db"


def load_sensor(sensor):
    sql = """
        SELECT ru.run_id, ru.run_time, r.value
        FROM readings r JOIN runs ru USING (run_id)
        WHERE r.sensor_id = ?
        ORDER BY ru.run_time
    """
    with sqlite3.connect(DB) as conn:
        return pd.read_sql(sql, conn, params=(sensor,), parse_dates=["run_time"])


def spc_analysis(sensor, n_base=300):
    df = load_sensor(sensor)

    # Baseline: first n_base runs. Sigma from the average moving range
    # (standard for individuals charts): sigma = MR-bar / 1.128
    base = df["value"].iloc[:n_base]
    mu = base.mean()
    sigma = base.diff().abs().mean() / 1.128
    ucl, lcl = mu + 3 * sigma, mu - 3 * sigma

    # Rule 1: point beyond 3 sigma
    df["beyond_3s"] = (df["value"] > ucl) | (df["value"] < lcl)

    # Rule 2: 8 or more consecutive points on the same side of the mean
    side = np.sign(df["value"] - mu)
    group = (side != side.shift()).cumsum()
    run_len = side.groupby(group).transform("size")
    df["run_of_8"] = (run_len >= 8) & (side != 0)

    # ASSUMED spec limits (SECOM has none): baseline mean +/- 4 sigma.
    usl, lsl = mu + 4 * sigma, mu - 4 * sigma
    m_all, s_all = df["value"].mean(), df["value"].std()
    cpk = min(usl - m_all, m_all - lsl) / (3 * s_all)

    limits = dict(mu=mu, sigma=sigma, ucl=ucl, lcl=lcl, usl=usl, lsl=lsl, cpk=cpk)
    return df, limits


if __name__ == "__main__":
    import plotly.graph_objects as go
    sensor = "s387"  # replace with a top detractor from query 3
    df, L = spc_analysis(sensor)
    print({k: round(v, 3) for k, v in L.items()})
    print("Beyond 3σ:", int(df.beyond_3s.sum()), "| Run-of-8 points:", int(df.run_of_8.sum()))
    print("Beyond 3σ in baseline (first 300):", int(df.iloc[:300].beyond_3s.sum()),
      "| after:", int(df.iloc[300:].beyond_3s.sum()))
    print("Above UCL:", int((df.value > L["ucl"]).sum()),
      "| Below LCL:", int((df.value < L["lcl"]).sum()))

    weekly = df.groupby(df.run_time.dt.to_period("W"))["value"].agg(["count", "mean", "std"]).round(1)
    print(weekly)

    import sqlite3
    runs = pd.read_sql("SELECT run_id, is_fail FROM runs", sqlite3.connect("data/secom.db"))
    m = df.merge(runs, on="run_id")
    print(df.value.describe())
    print(df.value.round(4).value_counts().head())
    print("Fail rate overall:", round(m.is_fail.mean(), 3))
    print("Fail rate among flagged spikes:", round(m[m.beyond_3s].is_fail.mean(), 3))
    
    fig = go.Figure(go.Scatter(x=df.run_time, y=df.value, mode="lines+markers"))
    for y in (L["ucl"], L["lcl"], L["mu"]):
        fig.add_hline(y=y, line_dash="dash")
    fig.show()