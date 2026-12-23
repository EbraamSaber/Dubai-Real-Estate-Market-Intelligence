"""Statistical analysis. Results go to database tables and reports/statistical_findings.md."""
from __future__ import annotations

from pathlib import Path

import duckdb
import numpy as np
import pandas as pd
import statsmodels.formula.api as smf
from scipy import stats
from statsmodels.tsa.seasonal import STL

ROOT = Path(__file__).resolve().parents[2]
DATABASE = ROOT / "data" / "processed" / "dubai.duckdb"
WINDOW = "month > as_of_month - INTERVAL 12 MONTH AND month <= as_of_month"


def bootstrap_ci(values: np.ndarray, statistic=np.median, rounds: int = 2000, seed: int = 7):
    rng = np.random.default_rng(seed)
    draws = [statistic(rng.choice(values, len(values))) for _ in range(rounds)]
    return tuple(np.quantile(draws, [0.025, 0.975]))


def spearman_row(frame: pd.DataFrame, a: str, b: str, seed: int = 7) -> dict:
    data = frame[[a, b]].dropna()
    rho, p = stats.spearmanr(data[a], data[b])
    rng = np.random.default_rng(seed)
    draws = []
    for _ in range(2000):
        index = rng.integers(0, len(data), len(data))
        draws.append(stats.spearmanr(data[a].to_numpy()[index], data[b].to_numpy()[index])[0])
    low, high = np.nanquantile(draws, [0.025, 0.975])
    return {"x": a, "y": b, "n": len(data), "rho": rho, "p_value": p, "ci_low": low, "ci_high": high}


def anomalies(con) -> pd.DataFrame:
    """Months in the last year that sit far outside an area's own previous 12 months."""
    frame = con.execute("""SELECT d.label, a.home_type, a.month, a.sales, a.median_psf, a.median_price
                           FROM sales_area_month a JOIN dim_area d USING (area_key)
                           ORDER BY 1, 2, 3""").df()
    as_of = con.execute("SELECT as_of_month FROM config").fetchall()[0][0]
    rows = []
    for (label, home), group in frame.groupby(["label", "home_type"]):
        group = group.set_index("month").asfreq("MS")
        metric = "median_psf" if home == "Apartment" else "median_price"
        for column, name in ((metric, "price level"), ("sales", "sales count")):
            values = np.log(group[column].where(group["sales"] >= 20))
            past = values.shift(1).rolling(12, min_periods=9)
            centre = past.median()
            spread = past.apply(lambda w: np.nanmedian(np.abs(w - np.nanmedian(w))), raw=True) * 1.4826
            z = (values - centre) / spread.clip(lower=0.05)
            recent = z[(z.index > pd.Timestamp(as_of) - pd.DateOffset(months=12)) & (z.abs() >= 3.5)]
            for month, value in recent.items():
                rows.append((label, home, month, name, value,
                             100 * (np.exp(values[month] - centre[month]) - 1)))
    return pd.DataFrame(rows, columns=["label", "home_type", "month", "measure", "robust_z",
                                       "gap_from_usual_pct"]).sort_values("robust_z", key=abs, ascending=False)


def run(database: Path = DATABASE):
    findings: list[tuple[str, str]] = []
    with duckdb.connect(str(database)) as con:
        kpi = con.execute("SELECT * FROM area_kpi WHERE sales >= 30").df()

        # 1. Apartment versus villa yield
        a = kpi[kpi.home_type == "Apartment"].gross_yield_pct.dropna().to_numpy()
        v = kpi[kpi.home_type == "Villa"].gross_yield_pct.dropna().to_numpy()
        p = stats.mannwhitneyu(a, v).pvalue
        findings.append(("Apartment versus villa gross yield",
            f"Median area yield is {np.median(a):.2f}% for apartments (n={len(a)} areas) and "
            f"{np.median(v):.2f}% for villas (n={len(v)}). Mann-Whitney p = {p:.2g}."))

        # 2. Off-plan versus ready, same area and bedrooms
        pairs = con.execute(f"""SELECT area_key, bedrooms,
              median(price_psf) FILTER (reg_type='Off-Plan') AS off,
              median(price_psf) FILTER (reg_type='Ready') AS ready
            FROM fact_sale, config
            WHERE home_type='Apartment' AND psf_ok AND bedrooms IS NOT NULL AND {WINDOW}
            GROUP BY ALL
            HAVING count(*) FILTER (reg_type='Off-Plan') >= 30 AND count(*) FILTER (reg_type='Ready') >= 30""").df()
        premium = (pairs.off / pairs.ready - 1) * 100
        low, high = bootstrap_ci(premium.to_numpy())
        findings.append(("Off-plan versus ready apartments (same area and bedrooms)",
            f"Across {len(pairs)} matched segments the median off-plan price per sq ft is "
            f"{premium.median():.1f}% above ready (95% CI {low:.1f}% to {high:.1f}%). "
            f"Wilcoxon p = {stats.wilcoxon(pairs.off, pairs.ready).pvalue:.2g}."))

        # 3. Correlations across apartment areas
        apartments = kpi[kpi.home_type == "Apartment"]
        correlations = pd.DataFrame([spearman_row(apartments, x, y) for x, y in (
            ("median_psf", "gross_yield_pct"), ("rent_growth_pct", "price_growth_pct"),
            ("sales", "median_psf"), ("volatility_pct", "price_growth_pct"))])
        for row in correlations.itertuples():
            findings.append((f"Association: {row.x} and {row.y} (apartment areas)",
                f"Spearman rho = {row.rho:.2f} (95% CI {row.ci_low:.2f} to {row.ci_high:.2f}, "
                f"p = {row.p_value:.2g}, n = {row.n}). Association only, not cause."))

        # 4. Regression: what goes with apartment price?
        sample = con.execute(f"""SELECT ln(price_aed) AS log_price, ln(sqft) AS log_size, bedrooms,
              CASE WHEN reg_type='Off-Plan' THEN 1 ELSE 0 END AS offplan, area_key,
              strftime(month, '%Y-%m') AS period
            FROM fact_sale, config
            WHERE home_type='Apartment' AND psf_ok AND bedrooms IS NOT NULL AND area_key IS NOT NULL
              AND sqft BETWEEN apt_min_sqft AND apt_max_sqft AND {WINDOW}""").df()
        base = smf.ols("log_price ~ log_size + bedrooms + offplan + C(period)", sample).fit()
        full = smf.ols("log_price ~ log_size + bedrooms + offplan + C(period) + C(area_key)", sample
                       ).fit(cov_type="HC1")
        findings.append(("Regression on apartment sale price (last 12 months)",
            f"n = {int(full.nobs):,}. Size, bedrooms, off-plan status and month explain R² = {base.rsquared:.2f}; "
            f"adding area raises it to {full.rsquared:.2f}. Holding these fixed, 10% more size goes with about "
            f"{full.params['log_size'] * 10:.1f}% higher price, and off-plan status with "
            f"{100 * (np.exp(full.params['offplan']) - 1):+.1f}%. View, floor and condition are not observed."))

        # 5. Seasonality
        for table, column, label in (("sales_market_month", "sales", "sales"),
                                     ("rent_market_month", "contracts", "rent contracts")):
            series = con.execute(f"SELECT month, {column} v FROM {table} WHERE home_type='All' "
                                 "AND month >= DATE '2015-01-01' ORDER BY month").df().set_index("month").v
            series.index = pd.DatetimeIndex(series.index, freq="MS")
            fit = STL(np.log(series), period=12, robust=True).fit()
            by_month = (np.exp(fit.seasonal.groupby(fit.seasonal.index.month).mean()) - 1) * 100
            strength = max(0.0, 1 - fit.resid.var() / (fit.resid + fit.seasonal).var())
            findings.append((f"Seasonality of {label} (STL, 2015 onwards)",
                f"Seasonal strength {strength:.2f} on a 0-1 scale. Typically highest in month "
                f"{by_month.idxmax()} ({by_month.max():+.0f}%) and lowest in month {by_month.idxmin()} "
                f"({by_month.min():+.0f}%)."))

        unusual = anomalies(con)
        findings.append(("Unusual market behaviour",
            f"{len(unusual)} area-months in the last year sit at least 3.5 robust deviations from the "
            "area's own previous 12 months. These are prompts to investigate, not proof of anything."))

        for name, frame in (("stat_correlations", correlations), ("anomaly_area", unusual),
                            ("stat_findings", pd.DataFrame(findings, columns=["topic", "finding"]))):
            con.register("frame", frame)
            con.execute(f"CREATE OR REPLACE TABLE {name} AS SELECT * FROM frame")
            con.unregister("frame")

    text = ["# Statistical Findings", "",
            "Generated by `src/analytics/statistics_tests.py`. Window: the 12 months to November 2026 "
            "unless stated.", ""]
    for topic, finding in findings:
        text += [f"## {topic}", "", finding, ""]
    (ROOT / "reports" / "statistical_findings.md").write_text("\n".join(text), encoding="utf-8")
    return findings


if __name__ == "__main__":
    for topic, finding in run():
        print(f"- {topic}: {finding}")
