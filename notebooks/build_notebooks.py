"""Write and execute the analysis notebooks. Usage: python notebooks/build_notebooks.py [name ...]"""
import sys
from pathlib import Path
import nbformat as nbf
from nbclient import NotebookClient

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "notebooks"
SETUP = '''from pathlib import Path
import duckdb, pandas as pd, numpy as np, matplotlib.pyplot as plt
ROOT = Path.cwd().parent
con = duckdb.connect(str(ROOT / "data" / "processed" / "dubai.duckdb"), read_only=True)
q = lambda sql: con.execute(sql).df()
BLUE, ORANGE, AQUA = "#257de0", "#f47230", "#00b894"
plt.rcParams.update({"figure.figsize": (10, 4), "axes.spines.top": False, "axes.spines.right": False,
                     "axes.grid": True, "grid.color": "#e7e7e7", "axes.axisbelow": True})
pd.set_option("display.max_colwidth", 60)
def save(folder, name):
    target = ROOT / "visuals" / folder
    target.mkdir(parents=True, exist_ok=True)
    plt.tight_layout(); plt.savefig(target / f"{name}.png", dpi=130); plt.show()'''

def lines(table, column, title, ylabel, name):
    return f'''d = q("SELECT month, home_type, {column} AS v FROM {table} WHERE home_type<>'All' AND month>=DATE '2015-01-01' ORDER BY month")
for home, colour in (("Apartment", BLUE), ("Villa", ORANGE)):
    part = d[d.home_type == home]
    plt.plot(part.month, part.v, color=colour, lw=2, label=home + "s")
plt.title("{title}"); plt.ylabel("{ylabel}"); plt.legend(frameon=False); save("eda", "{name}")'''

NOTEBOOKS = {
"01_Data_Sources_and_Quality": [
 "# Data sources and quality\nWhat was downloaded, and what happened to every row. Full report: `reports/data_quality_report.md`.",
 SETUP,
 '''import json
manifest = json.loads(sorted((ROOT / "data" / "raw").glob("manifest_*.json"))[-1].read_text())
files = pd.DataFrame([{"source": k.split("/")[0], "bytes": v["bytes"], "licence": v["licence"]} for k, v in manifest.items()])
files.groupby(["source", "licence"]).bytes.agg(["count", "sum"]).rename(columns={"count": "files", "sum": "bytes"})''',
 "## Scope filter\nEvery row is kept as a home, excluded, or quarantined.",
 'q("SELECT scope_status, count(*) AS rows FROM sale_classified GROUP BY 1 ORDER BY 2 DESC")',
 'q("SELECT scope_status, count(*) AS rows FROM rent_classified GROUP BY 1 ORDER BY 2 DESC")',
 "## Villa size basis changed\nThis is why villa price per square foot is not compared across years.",
 '''q("""SELECT year(month) AS year, home_type, round(median(sqft)) AS median_sqft, count(*) AS sales
       FROM fact_sale WHERE month >= DATE '2019-01-01' GROUP BY ALL ORDER BY home_type, year""")''',
],
"02_Exploratory_Analysis": [
 "# Exploratory analysis\nSales, rents, price levels and off-plan share. Residential homes only.",
 SETUP,
 lines("sales_market_month", "sales", "Homes sold per month", "sales", "sales_per_month"),
 lines("sales_market_month", "median_price", "Median sale price", "AED", "median_price"),
 lines("rent_market_month", "median_rent", "Median annual rent (lease start month)", "AED per year", "median_rent"),
 "## Price distribution (last 12 months)",
 '''d = q("""SELECT home_type, price_aed FROM fact_sale, config WHERE price_ok AND month > as_of_month - INTERVAL 12 MONTH AND month <= as_of_month""")
fig, ax = plt.subplots()
ax.boxplot([d[d.home_type==h].price_aed/1e6 for h in ("Apartment","Villa")], tick_labels=["Apartments","Villas"], showfliers=False, orientation="horizontal")
ax.set_title("Sale price distribution, outliers hidden from the plot only"); ax.set_xlabel("AED million"); save("eda", "price_distribution")''',
 '''d = q("SELECT year(month) AS year, avg((reg_type='Off-Plan')::INT)*100 AS offplan_pct FROM fact_sale WHERE month>=DATE '2015-01-01' AND month<=DATE '2026-11-01' GROUP BY 1 ORDER BY 1")
plt.bar(d.year.astype(str), d.offplan_pct, color=BLUE); plt.title("Off-plan share of home sales (2026 to November)"); plt.ylabel("%"); save("eda", "offplan_share")''',
],
"03_Statistical_Analysis": [
 "# Statistical analysis\nProduced by `src/analytics/statistics_tests.py`. Associations are not causes.",
 SETUP,
 '''for row in q("SELECT * FROM stat_findings").itertuples():
    print(f"{row.topic}\\n  {row.finding}\\n")''',
 '''d = q("SELECT median_psf, gross_yield_pct FROM area_kpi WHERE home_type='Apartment' AND sales>=30 AND gross_yield_pct IS NOT NULL AND median_psf IS NOT NULL")
plt.scatter(d.median_psf, d.gross_yield_pct, color=BLUE, edgecolor="white"); plt.title("Dearer apartment areas tend to yield less")
plt.xlabel("Median price per sq ft (AED)"); plt.ylabel("Gross yield (%)"); save("statistics", "price_vs_yield")''',
 '''from statsmodels.tsa.seasonal import STL
s = q("SELECT month, contracts FROM rent_market_month WHERE home_type='All' AND month>=DATE '2015-01-01' ORDER BY month").set_index("month").contracts
s.index = pd.DatetimeIndex(s.index, freq="MS")
fit = STL(np.log(s), period=12, robust=True).fit(); fit.plot(); save("statistics", "rent_seasonality")''',
],
"04_Investment_Analysis": [
 "# Investment analysis\nGross yield, the Opportunity Score and how much the assumptions matter. Gross yield is before all costs.",
 SETUP,
 '''q("""SELECT label, home_type, round(score,1) AS score, rank, rank_p05, rank_p95, rank_6m_earlier,
              round(gross_yield_pct,2) AS yield_pct, round(price_growth_pct,1) AS price_chg, round(rent_growth_pct,1) AS rent_chg,
              sales, round(volatility_pct,1) AS volatility
       FROM score_area WHERE rank <= 10 ORDER BY home_type, rank""")''',
 'q("SELECT * FROM score_sensitivity")',
 '''d = q("SELECT label, score FROM score_area WHERE home_type='Apartment' ORDER BY rank LIMIT 10")
plt.barh(d.label.str.slice(0,45), d.score, color=BLUE); plt.gca().invert_yaxis(); plt.title("Top apartment areas by Opportunity Score"); save("statistics", "score_top10")''',
 "**Read with care:** rankings move when the window moves, and villa rankings much more than apartment rankings.",
],
"05_Clustering": [
 "# Clustering apartment areas\nK-Means, hierarchical and DBSCAN compared. The structure found is weak, so clusters are loose profiles.",
 SETUP,
 'q("SELECT * FROM cluster_comparison")',
 'q("SELECT * FROM cluster_profile ORDER BY cluster")',
 '''d = q("SELECT c.cluster_name, s.median_psf, s.gross_yield_pct FROM cluster_area c JOIN score_area s USING (area_key, home_type)")
for (name, g), colour in zip(d.groupby("cluster_name"), (BLUE, ORANGE, AQUA)):
    plt.scatter(g.median_psf, g.gross_yield_pct, color=colour, label=name, edgecolor="white", s=60)
plt.legend(frameon=False); plt.xlabel("Median price per sq ft (AED)"); plt.ylabel("Gross yield (%)"); plt.title("Cluster profiles"); save("machine_learning", "clusters")''',
],
"06_Forecasting_and_Evaluation": [
 "# Forecasting and model evaluation\nChronological splits, baselines first. Code: `src/modeling/forecasting.py`.",
 SETUP,
 'q("SELECT metric, series, horizon, model, round(test_mae) AS mae, round(naive_test_mae) AS naive_mae, round(test_mape,1) AS mape, reliable FROM forecast_selection ORDER BY reliable DESC, metric, series")',
 'q("SELECT * FROM forecast_output")',
 '''d = q("""SELECT target, predicted, actual FROM forecast_errors e JOIN forecast_selection s USING (metric, series, horizon, model)
        WHERE e.split='test' AND series='Dubai apartments' AND metric='rent_annual' AND horizon=6 ORDER BY target""")
plt.plot(d.target, d.actual, color=BLUE, lw=2, label="Recorded"); plt.plot(d.target, d.predicted, color=ORANGE, lw=2, label="6-month forecast")
plt.title("Market apartment rent: unseen test months"); plt.ylabel("AED per year"); plt.legend(frameon=False); save("machine_learning", "rent_backtest")''',
 "## Residuals across all test forecasts of the chosen models",
 '''d = q("""SELECT metric, (predicted/actual-1)*100 AS miss FROM forecast_errors e JOIN forecast_selection s USING (metric, series, horizon, model) WHERE split='test'""")
fig, axes = plt.subplots(1, 2)
for ax, (m, g) in zip(axes, d.groupby("metric")):
    ax.hist(g.miss, bins=30, color=BLUE, edgecolor="white"); ax.axvline(0, color="#191919", lw=1); ax.set_title(m); ax.set_xlabel("miss (%)")
save("machine_learning", "residuals")''',
 "## What the pooled XGBoost model leans on (SHAP)",
 '''d = q("SELECT * FROM forecast_importance")
plt.barh(d.feature, d.mean_abs_shap, color=BLUE); plt.gca().invert_yaxis(); plt.title("Mean |SHAP|, 6-month price change model"); save("machine_learning", "shap")''',
],
"07_Geospatial_Analysis": [
 "# Geospatial analysis\nDLD areas matched by name to OpenStreetMap boundaries (© OpenStreetMap contributors, ODbL). Unmatched areas are not drawn.",
 SETUP,
 'q("SELECT matched_by, count(*) AS areas FROM geo_match GROUP BY 1")',
 '''import geopandas as gpd
shapes = gpd.read_file(ROOT / "data" / "processed" / "areas.geojson")
kpi = q("SELECT area_key, median_psf, gross_yield_pct FROM area_kpi WHERE home_type='Apartment'")
m = shapes.merge(kpi, on="area_key", how="left")
for column, title, name in (("median_psf", "Apartment median price per sq ft (AED)", "map_price"), ("gross_yield_pct", "Apartment gross yield (%)", "map_yield")):
    ax = m.plot(column=column, cmap="Blues", legend=True, edgecolor="#888888", linewidth=0.4, figsize=(10, 7), missing_kwds={"color": "#e4e1d8"})
    ax.set_title(title); ax.set_axis_off(); save("eda", name)''',
],
}

only = sys.argv[1:]
for name, cells in NOTEBOOKS.items():
    if only and name not in only: continue
    nb = nbf.v4.new_notebook()
    nb.metadata["kernelspec"] = {"name": "python3", "display_name": "Python 3", "language": "python"}
    for cell in cells:
        is_md = cell.startswith(("# ", "## ", "**"))
        nb.cells.append(nbf.v4.new_markdown_cell(cell) if is_md else nbf.v4.new_code_cell(cell))
    NotebookClient(nb, timeout=600, resources={"metadata": {"path": str(OUT)}}).execute()
    errors = [o for c in nb.cells if c.cell_type == "code" for o in c.outputs if o.output_type == "error"]
    warnings = [o.text[:150] for c in nb.cells if c.cell_type == "code" for o in c.outputs if o.output_type == "stream" and o.name == "stderr"]
    nbf.write(nb, OUT / f"{name}.ipynb")
    print(name, "| code cells", sum(c.cell_type == "code" for c in nb.cells), "| errors", len(errors), "| stderr", warnings[:2])
