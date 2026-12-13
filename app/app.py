from pathlib import Path
import sqlite3

import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
from dash import Dash, dcc, html, dash_table, Input, Output

from spc import spc_analysis, DB
from doe import make_doe_data, run_anova, main_effects, interaction_table

ROOT = Path(__file__).resolve().parent.parent


def run_sql(sql):
    with sqlite3.connect(DB) as conn:
        return pd.read_sql(sql, conn)


def sql_file(name):
    return (ROOT / "sql" / name).read_text()


# ---------- Precompute data ----------
runs = run_sql("SELECT * FROM runs")
overall_yield = 1 - runs["is_fail"].mean()
rolling = run_sql(sql_file("02_rolling_fail_rate.sql"))
detractors = run_sql(sql_file("03_top_detractors.sql"))
sensors = sorted(run_sql("SELECT DISTINCT sensor_id FROM readings")["sensor_id"],
                 key=lambda s: int(s[1:]))
default_sensor = "s115"

doe_df = make_doe_data()
anova = run_anova(doe_df).round(4).fillna("")
effects = main_effects(doe_df)

# ---------- Static figures ----------
yield_fig = px.line(rolling, x="run_time", y="rolling_fail_rate",
                    title="Rolling fail rate (50-run window, from SQL window function)",
                    labels={"run_time": "Run time", "rolling_fail_rate": "Rolling fail rate"})
yield_fig.update_yaxes(tickformat=".0%")

effects_fig = go.Figure()
for _, row in effects.iterrows():
    effects_fig.add_scatter(x=["Low", "High"], y=[row["low"], row["high"]],
                            mode="lines+markers", name=row["factor"])
effects_fig.update_layout(title="Main effects on etch rate (simulated)",
                          yaxis_title="Mean etch rate")

inter = interaction_table(doe_df)
inter["pressure"] = inter["pressure"].map({-1: "Low pressure", 1: "High pressure"})
inter["temp"] = inter["temp"].map({-1: "Low temp", 1: "High temp"})
inter_fig = px.line(inter, x="temp", y="etch_rate", color="pressure", markers=True,
                    title="Temperature x Pressure interaction (simulated)",
                    labels={"temp": "Temp", "etch_rate": "Etch rate"})

# ---------- App layout ----------
app = Dash(__name__)
server = app.server  # needed for deployment

app.layout = html.Div(
    style={"maxWidth": "1100px", "margin": "auto", "fontFamily": "sans-serif"},
    children=[
        html.H1("Semiconductor Yield Monitor"),
        html.P("SECOM dataset (UCI) | SQL + SPC + DOE | DOE tab uses simulated data"),
        dcc.Tabs([
            dcc.Tab(label="Yield Overview", children=[
                html.H3(f"Overall yield: {overall_yield:.1%}  |  Runs: {len(runs):,}"),
                dcc.Graph(figure=yield_fig),
                html.H4("Top 10 yield-detractor sensors (SQL query 03)"),
                html.P(["Scores measure how much a sensor's mean differs between failed and "
                       "passed runs. ", html.Span("s249 ", style={"color":"red"}), 
                       "and ", html.Span("s387 ", style={"color":"red"}),
                       "are zero in 98.6% of runs, so their scores "
                       "rest on 22 non-zero readings each. Treat them with caution."]),
                dash_table.DataTable(data=detractors.to_dict("records"),
                                     columns=[{"name": c, "id": c} for c in detractors.columns]),
            ]),
            dcc.Tab(label="SPC", children=[
                dcc.Dropdown(sensors, default_sensor, id="sensor", clearable=False),
                html.H4(id="cpk-text"),
                dcc.Graph(id="spc-fig"),
            ]),
            dcc.Tab(label="DOE (simulated)", children=[
                dcc.Graph(figure=effects_fig),
                dcc.Graph(figure=inter_fig),
                html.H4("ANOVA table"),
                dash_table.DataTable(data=anova.to_dict("records"),
                                     columns=[{"name": c, "id": c} for c in anova.columns]),
            ]),
        ]),
    ],
)


@app.callback(Output("spc-fig", "figure"), Output("cpk-text", "children"),
              Input("sensor", "value"))
def update_spc(sensor):
    df, L = spc_analysis(sensor)
    fig = go.Figure()
    fig.add_scatter(x=df["run_time"], y=df["value"], mode="lines+markers",
                    marker_size=4, name="Reading")
    bad = df[df["beyond_3s"]]
    fig.add_scatter(x=bad["run_time"], y=bad["value"], mode="markers",
                    marker=dict(color="red", size=9), name="Beyond 3σ")
    run8 = df[df["run_of_8"]]
    fig.add_scatter(x=run8["run_time"], y=run8["value"], mode="markers",
                    marker=dict(color="orange", symbol="diamond", size=7), name="8-in-a-row")
    for y, label in [(L["ucl"], "UCL"), (L["lcl"], "LCL"), (L["mu"], "Mean")]:
        fig.add_hline(y=y, line_dash="dash", annotation_text=label)
    fig.update_layout(title=f"Individuals chart: {sensor} (baseline = first 300 runs)")
    text = (f"Cpk = {L['cpk']:.2f}  (assumed spec limits: baseline mean ± 4σ)  |  "
            f"{int(df['beyond_3s'].sum())} points beyond 3σ")
    return fig, text


if __name__ == "__main__":
    app.run(debug=True)