import itertools
import numpy as np
import pandas as pd
import statsmodels.api as sm
import statsmodels.formula.api as smf


def make_doe_data(seed=42):
    """2^3 full factorial, 3 replicates. SIMULATED data for demonstration."""
    rng = np.random.default_rng(seed)
    rows = [dict(temp=t, pressure=p, flow=f)
            for t, p, f in itertools.product([-1, 1], repeat=3)
            for _ in range(3)]
    df = pd.DataFrame(rows)
    df["etch_rate"] = (
        100
        + 8 * df["temp"]                    # strong main effect
        + 3 * df["pressure"]                # moderate main effect
        + 0.5 * df["flow"]                  # basically negligible
        + 4 * df["temp"] * df["pressure"]   # interaction
        + rng.normal(0, 2, len(df))         # noise
    )
    return df


def run_anova(df):
    model = smf.ols("etch_rate ~ C(temp) * C(pressure) * C(flow)", data=df).fit()
    table = sm.stats.anova_lm(model, typ=2).reset_index()
    table = table.rename(columns={"index": "term", "PR(>F)": "p_value"})
    return table


def main_effects(df):
    out = []
    for factor in ["temp", "pressure", "flow"]:
        m = df.groupby(factor)["etch_rate"].mean()
        out.append(dict(factor=factor, low=m[-1], high=m[1], effect=m[1] - m[-1]))
    return pd.DataFrame(out)


def interaction_table(df):
    return df.groupby(["temp", "pressure"])["etch_rate"].mean().reset_index()


if __name__ == "__main__":
    df = make_doe_data()
    print(run_anova(df).round(4))
    print(main_effects(df).round(2))