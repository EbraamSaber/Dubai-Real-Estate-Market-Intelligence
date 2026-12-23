"""Investment Opportunity Score per area and home type, with sensitivity checks.

Baseline: 0.30 price growth + 0.25 yield + 0.20 rent growth + 0.15 activity + 0.10 stability.
The weights are assumptions. Rows missing any part are not scored (no zero-filling, no re-weighting).
"""
from __future__ import annotations

from pathlib import Path

import duckdb
import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[2]
DATABASE = ROOT / "data" / "processed" / "dubai.duckdb"

WEIGHTS = {"price_growth": 0.30, "yield": 0.25, "rent_growth": 0.20,
           "activity": 0.15, "stability": 0.10}
# component -> (source column, +1 if higher is better, -1 if lower is better)
COMPONENTS = {"price_growth": ("price_growth_pct", 1), "yield": ("gross_yield_pct", 1),
              "rent_growth": ("rent_growth_pct", 1), "activity": ("sales", 1),
              "stability": ("volatility_pct", -1)}
MIN_SALES = 30
KEY = ["area_key", "home_type"]


def eligible(kpi: pd.DataFrame) -> pd.DataFrame:
    """Rows with every component present and enough sales."""
    needed = [column for column, _ in COMPONENTS.values()]
    return kpi[kpi[needed].notna().all(axis=1) & (kpi["sales"] >= MIN_SALES)].copy()


def normalise(frame: pd.DataFrame, method: str = "rank") -> pd.DataFrame:
    """Scale each component to 0-100 within home type; 100 is always best."""
    out = pd.DataFrame(index=frame.index)
    for name, (column, direction) in COMPONENTS.items():
        values = frame[column] * direction
        groups = values.groupby(frame["home_type"])
        if method == "rank":
            size = groups.transform("size")
            out[name] = (groups.rank() - 1) / (size - 1).clip(lower=1) * 100
        elif method == "minmax":
            low, high = groups.transform("quantile", 0.05), groups.transform("quantile", 0.95)
            out[name] = ((values - low) / (high - low).replace(0, np.nan) * 100).clip(0, 100).fillna(50)
        else:
            raise ValueError(method)
    return out


def score(parts: pd.DataFrame, weights: dict = WEIGHTS) -> pd.Series:
    total = sum(weights.values())
    return sum(parts[name] * weight for name, weight in weights.items()) / total


def rank_within_type(values: pd.Series, home_type: pd.Series) -> pd.Series:
    return values.groupby(home_type).rank(ascending=False, method="min")


def sensitivity(frame: pd.DataFrame, draws: int = 5000, seed: int = 7):
    """How much do ranks move when the assumptions change?"""
    home = frame["home_type"]
    parts = normalise(frame)
    base = rank_within_type(score(parts), home)
    scenarios = {}
    for name in WEIGHTS:
        for factor, label in ((0.5, "-50%"), (1.5, "+50%")):
            scenarios[f"{name} {label}"] = score(parts, {**WEIGHTS, name: WEIGHTS[name] * factor})
    scenarios["equal weights"] = score(parts, dict.fromkeys(WEIGHTS, 1))
    scenarios["min-max scaling"] = score(normalise(frame, "minmax"))
    rows = []
    for label, values in scenarios.items():
        ranks = rank_within_type(values, home)
        rows.append({"scenario": label,
                     "spearman": float(base.corr(ranks, method="spearman")),
                     "max_rank_move": int((ranks - base).abs().max())})
    # Random weights centred on the baseline: these vary assumptions, not data.
    rng = np.random.default_rng(seed)
    samples = rng.dirichlet(np.array(list(WEIGHTS.values())) * 20, size=draws)
    matrix = parts[list(WEIGHTS)].to_numpy() @ samples.T
    ranks = pd.DataFrame(matrix, index=frame.index).groupby(home).rank(ascending=False, method="min")
    spread = pd.DataFrame({"rank_p05": ranks.quantile(0.05, axis=1),
                           "rank_p95": ranks.quantile(0.95, axis=1),
                           "top10_share": (ranks <= 10).mean(axis=1)})
    return pd.DataFrame(rows), spread


def kpis_for(con: duckdb.DuckDBPyConnection, as_of: str) -> pd.DataFrame:
    """Recompute area KPIs for another end month."""
    con.execute("UPDATE config SET as_of_month = CAST(? AS DATE)", [as_of])
    con.execute((ROOT / "sql" / "investment_kpis.sql").read_text(encoding="utf-8"))
    return con.execute("SELECT * FROM area_kpi").df()


def run(database: Path = DATABASE):
    with duckdb.connect(str(database)) as con:
        as_of = str(con.execute("SELECT as_of_month FROM config").fetchall()[0][0])
        earlier = kpis_for(con, "2026-05-01")
        current = kpis_for(con, as_of)  # restores the configured window

        frame = eligible(current).reset_index(drop=True)
        parts = normalise(frame)
        scenarios, spread = sensitivity(frame)
        result = frame.join(parts.add_prefix("part_")).join(spread)
        result["score"] = score(parts)
        result["rank"] = rank_within_type(result["score"], result["home_type"])

        old = eligible(earlier).reset_index(drop=True)
        old["rank_6m_earlier"] = rank_within_type(score(normalise(old)), old["home_type"])
        result = result.merge(old[KEY + ["rank_6m_earlier"]], on=KEY, how="left")

        con.register("result_df", result)
        con.execute("CREATE OR REPLACE TABLE score_area AS SELECT * FROM result_df")
        con.register("scenario_df", scenarios)
        con.execute("CREATE OR REPLACE TABLE score_sensitivity AS SELECT * FROM scenario_df")
    return result, scenarios, len(current) - len(frame)


if __name__ == "__main__":
    result, scenarios, unscored = run()
    print(f"scored {len(result)} area/home-type rows; {unscored} have insufficient data")
    print(scenarios.round(3).to_string(index=False))
    both = result.dropna(subset=["rank_6m_earlier"])
    print("rank correlation with window ending 6 months earlier:",
          both.groupby("home_type").apply(
              lambda g: round(g["rank"].corr(g["rank_6m_earlier"], method="spearman"), 2)).to_dict())
    columns = ["label", "home_type", "score", "rank", "rank_p05", "rank_p95", "rank_6m_earlier",
               "gross_yield_pct", "price_growth_pct", "rent_growth_pct", "sales", "volatility_pct"]
    print(result.sort_values(["home_type", "rank"]).groupby("home_type").head(8)[columns]
          .round(1).to_string(index=False))
