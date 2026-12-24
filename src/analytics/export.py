"""Export the one set of results used by every product.

shared/data and shared/geography feed the web dashboard and the presentation (statistics only,
never individual records). Parquet model tables feed Power BI.
"""
from __future__ import annotations

import json
import math
import shutil
from pathlib import Path

import duckdb
import pandas as pd

ROOT = Path(__file__).resolve().parents[2]
DATABASE = ROOT / "data" / "processed" / "dubai.duckdb"
WEB = ROOT / "shared" / "data"
GEOGRAPHY = ROOT / "shared" / "geography"
POWERBI = ROOT / "data" / "processed" / "powerbi"


def records(con, sql: str, digits: int = 2) -> list[dict]:
    """Query result as JSON-safe records."""
    frame = con.execute(sql).df()
    for column in frame.columns:
        if pd.api.types.is_datetime64_any_dtype(frame[column]):
            frame[column] = frame[column].dt.strftime("%Y-%m")
    out = []
    for row in frame.astype(object).where(frame.notna(), None).to_dict("records"):
        for key, value in row.items():
            if isinstance(value, float):
                row[key] = None if math.isnan(value) else round(value, digits)
        out.append(row)
    return out


def write(name: str, data) -> None:
    WEB.mkdir(parents=True, exist_ok=True)
    (WEB / f"{name}.json").write_text(json.dumps(data, ensure_ascii=False, separators=(",", ":"), default=str),
                                      encoding="utf-8")


UNMAPPED_REASON = "No boundary, outline or place point with a matching name in the OpenStreetMap extract"


def geography(con) -> dict:
    """Copy the map shapes, list unmapped areas and return coverage counts."""
    GEOGRAPHY.mkdir(parents=True, exist_ok=True)
    shutil.copyfile(ROOT / "data" / "processed" / "areas.geojson", GEOGRAPHY / "areas.geojson")
    sales = """(SELECT area_key, sum(sales) AS sales FROM area_kpi GROUP BY area_key)"""
    write("unmapped", records(con, f"""
        SELECT d.area_key, d.label, coalesce(k.sales, 0) AS sales FROM dim_area d LEFT JOIN {sales} k USING (area_key)
        WHERE d.area_key NOT IN (SELECT area_key FROM geo_match) ORDER BY sales DESC, label"""))
    counts = dict(con.execute("SELECT kind, count(*) FROM geo_match GROUP BY 1").fetchall())
    share = con.execute(f"""SELECT sum(sales) FILTER (area_key IN (SELECT area_key FROM geo_match WHERE kind <> 'point'))
                            / sum(sales) FROM {sales}""").fetchall()[0][0]
    total = con.execute("SELECT count(*) FROM dim_area").fetchall()[0][0]
    return {"boundary": counts.get("boundary", 0), "outline": counts.get("outline", 0), "point": counts.get("point", 0),
            "unmapped": total - sum(counts.values()), "shapeSalesShare": round(share, 4)}


def time_stability(con) -> dict:
    """Rank correlation between the current score and the window ending six months earlier."""
    frame = con.execute("SELECT home_type, rank, rank_6m_earlier FROM score_area WHERE rank_6m_earlier IS NOT NULL").df()
    return {home: round(float(g["rank"].corr(g["rank_6m_earlier"], method="spearman")), 2)
            for home, g in frame.groupby("home_type")}


def web(con) -> None:
    one = lambda sql: con.execute(sql).fetchall()[0]
    as_of = one("SELECT as_of_month, min_sample FROM config")
    write("meta", {
        "asOf": as_of[0].strftime("%Y-%m"), "minSample": as_of[1], "retrieved": sorted((ROOT / "data" / "raw" / "sales_hf").glob("*/*.parquet"))[-1].parent.name,
        "sales": one("SELECT count(*) FROM fact_sale")[0], "rents": one("SELECT count(*) FROM fact_rent")[0],
        "salesTo": str(one("SELECT max(sale_date) FROM fact_sale")[0]),
        "areas": one("SELECT count(*) FROM dim_area")[0],
        "rawSales": one("SELECT count(*) FROM stg_sale")[0], "rawRents": one("SELECT count(*) FROM stg_rent")[0],
        "homeSales": one("SELECT count(*) FROM sale_classified WHERE scope_status = 'home'")[0],
        "homeRents": one("SELECT count(*) FROM rent_classified WHERE scope_status = 'home'")[0],
        "forecastTests": one("SELECT count(*) FROM forecast_selection")[0],
        "forecastPassed": one("SELECT sum(reliable::INT) FROM forecast_selection")[0],
        "map": geography(con),
    })
    # trailing-12-month headline figures, computed from records (never from monthly medians)
    window = ("FROM {t}, config WHERE month > as_of_month - INTERVAL {a} MONTH "
              "AND month <= as_of_month - INTERVAL {b} MONTH")
    headline = {}
    for home in ("All", "Apartment", "Villa"):
        only = "" if home == "All" else f" AND home_type = '{home}'"
        item = {}
        for key, a, b in (("now", 12, 0), ("before", 24, 12)):
            sale = one("SELECT count(*), sum(price_aed) FILTER (price_ok), median(price_aed) FILTER (price_ok), "
                       "median(price_psf) FILTER (psf_ok), avg((reg_type='Off-Plan')::INT) "
                       + window.format(t="fact_sale", a=a, b=b) + only)
            rent = one("SELECT count(*), median(annual_aed) FILTER (rent_ok) "
                       + window.format(t="fact_rent", a=a, b=b) + only)
            item[key] = dict(zip(("sales", "value", "medianPrice", "medianPsf", "offplan"), sale))
            item[key].update(contracts=rent[0], medianRent=rent[1])
        item["yield"] = one("SELECT sum(gross_yield_pct * sales) / sum(sales) FROM yield_segment" +
                            ("" if home == "All" else f" WHERE home_type = '{home}'"))[0]
        headline[home] = item
    write("headline", headline)
    write("market", {
        "sales": records(con, "SELECT * FROM sales_market_month WHERE month >= DATE '2012-01-01' ORDER BY month"),
        "rents": records(con, "SELECT * FROM rent_market_month WHERE month >= DATE '2012-01-01' "
                              "AND month <= (SELECT as_of_month FROM config) ORDER BY month"),
    })
    write("bedrooms", {
        "sales": records(con, """
            SELECT home_type, bedrooms, reg_type, count(*) AS sales, median(price_aed) FILTER (price_ok) AS median_price,
                   median(price_psf) FILTER (psf_ok) AS median_psf
            FROM fact_sale, config WHERE bedrooms IS NOT NULL AND month > as_of_month - INTERVAL 12 MONTH
              AND month <= as_of_month GROUP BY ALL HAVING count(*) >= 30 ORDER BY 1, 2, 3""", digits=0),
        "rents": records(con, """
            SELECT home_type, bedrooms, count(*) AS contracts, median(annual_aed) FILTER (rent_ok) AS median_rent,
                   median(annual_aed) FILTER (rent_ok AND renewal = 0) AS median_rent_new
            FROM fact_rent, config WHERE bedrooms IS NOT NULL AND month > as_of_month - INTERVAL 12 MONTH
              AND month <= as_of_month GROUP BY ALL HAVING count(*) >= 30 ORDER BY 1, 2""", digits=0),
    })
    write("areas", records(con, """
        SELECT k.*, s.score, s.rank, s.rank_p05, s.rank_p95, s.rank_6m_earlier,
               s.part_price_growth, s.part_yield, s.part_rent_growth, s.part_activity, s.part_stability,
               c.cluster_name, y.matched_sales, g.kind AS map_kind
        FROM area_kpi k
        LEFT JOIN score_area s USING (area_key, home_type)
        LEFT JOIN cluster_area c USING (area_key, home_type)
        LEFT JOIN yield_area y USING (area_key, home_type)
        LEFT JOIN geo_match g USING (area_key)
        WHERE k.sales >= 30 OR k.contracts >= 30
        ORDER BY k.sales DESC"""))
    write("series", records(con, """
        WITH s AS (SELECT area_key, home_type, month, sales, median_psf, median_price FROM sales_area_month, config
                   WHERE month >= DATE '2019-01-01'),
             r AS (SELECT area_key, home_type, month, contracts, median_rent FROM rent_area_month, config
                   WHERE month >= DATE '2019-01-01')
        SELECT area_key, home_type, month, sales,
               CASE WHEN sales >= 10 THEN median_psf END AS psf,
               CASE WHEN sales >= 10 THEN median_price END AS price,
               contracts, CASE WHEN contracts >= 10 THEN median_rent END AS rent
        FROM s FULL JOIN r USING (area_key, home_type, month)
        WHERE (area_key, home_type) IN (SELECT area_key, home_type FROM area_kpi WHERE sales >= 30 OR contracts >= 30)
        ORDER BY area_key, home_type, month""", digits=0))
    write("segments", records(con, """
        WITH s AS (SELECT area_key, home_type, bedrooms, reg_type, sales, median_price, median_psf
                   FROM sales_segment_ttm WHERE sales >= 30 AND bedrooms IS NOT NULL),
             r AS (SELECT area_key, home_type, bedrooms, contracts, median_rent, median_rent_new
                   FROM rent_segment_ttm WHERE contracts >= 30 AND bedrooms IS NOT NULL)
        SELECT area_key, home_type, bedrooms, reg_type, sales, median_price, median_psf,
               contracts, median_rent, median_rent_new
        FROM s FULL JOIN r USING (area_key, home_type, bedrooms)""", digits=0))
    write("forecasts", {
        "selection": records(con, "SELECT * FROM forecast_selection ORDER BY metric, series, horizon"),
        "output": records(con, "SELECT * FROM forecast_output ORDER BY metric, series, horizon"),
        "history": records(con, """
            SELECT 'sale_psf' AS metric, 'Dubai apartments' AS series, month, median_psf AS value
            FROM sales_market_month WHERE home_type='Apartment' AND month >= DATE '2019-01-01'
            UNION ALL SELECT 'rent_annual', 'Dubai apartments', month, median_rent FROM rent_market_month
            WHERE home_type='Apartment' AND month >= DATE '2019-01-01' AND month <= (SELECT as_of_month FROM config)
            UNION ALL SELECT 'sale_psf', d.label, a.month, a.median_psf FROM sales_area_month a JOIN dim_area d USING (area_key)
            WHERE home_type='Apartment' AND month >= DATE '2019-01-01'
              AND d.label IN (SELECT series FROM forecast_selection WHERE metric='sale_psf')
            UNION ALL SELECT 'rent_annual', d.label, a.month, a.median_rent FROM rent_area_month a JOIN dim_area d USING (area_key)
            WHERE home_type='Apartment' AND month >= DATE '2019-01-01'
              AND d.label IN (SELECT series FROM forecast_selection WHERE metric='rent_annual')
            ORDER BY 1, 2, 3""", digits=0),
        "backtest": records(con, """
            SELECT e.metric, e.series, e.horizon, e.target AS month, e.predicted
            FROM forecast_errors e JOIN forecast_selection s USING (metric, series, horizon, model)
            WHERE e.split='test' ORDER BY 1, 2, 3, 4""", digits=0),
    })
    write("insights", {
        "findings": records(con, "SELECT * FROM stat_findings"),
        "anomalies": records(con, "SELECT * FROM anomaly_area LIMIT 40"),
        "clusters": records(con, "SELECT * FROM cluster_profile ORDER BY cluster"),
        "clusterSilhouette": one("SELECT silhouette FROM cluster_comparison, (SELECT count(*) k FROM cluster_profile) c "
                                 "WHERE method='kmeans' AND cluster_comparison.k = c.k")[0],
        "sensitivity": records(con, "SELECT * FROM score_sensitivity", digits=3),
        "timeStability": time_stability(con),
    })


def powerbi(con) -> None:
    POWERBI.mkdir(parents=True, exist_ok=True)
    tables = {
        "fact_sale": """SELECT month, area_key, home_type, bedrooms,
                               CASE WHEN home_type = 'Villa' THEN 'any' ELSE band END AS band, reg_type, price_aed, sqft,
                               price_psf, price_ok, psf_ok FROM fact_sale WHERE month <= (SELECT as_of_month FROM config)
                               AND month >= DATE '2015-01-01'""",
        "fact_rent": """SELECT month, area_key, home_type, bedrooms,
                               CASE WHEN home_type = 'Villa' THEN 'any' ELSE band END AS band, annual_aed, renewal, rent_ok
                        FROM fact_rent WHERE month <= (SELECT as_of_month FROM config) AND month >= DATE '2015-01-01'""",
        "dim_area": """SELECT d.area_key, d.label AS area, d.area_name, d.community,
                              coalesce(g.kind, 'unmapped') AS map_kind FROM dim_area d LEFT JOIN geo_match g USING (area_key)""",
        "dim_date": """SELECT month, year, 'Q' || quarter AS quarter, month_no, strftime(month, '%b %Y') AS month_name,
                              CASE WHEN month > (SELECT as_of_month FROM config) - INTERVAL 12 MONTH THEN 'Last 12 months'
                                   WHEN month > (SELECT as_of_month FROM config) - INTERVAL 24 MONTH THEN 'Previous 12 months'
                                   ELSE 'Earlier' END AS period
                       FROM dim_date WHERE month >= DATE '2015-01-01' AND month <= (SELECT as_of_month FROM config)""",
        "dim_home_type": "SELECT * FROM (VALUES ('Apartment'), ('Villa')) t(home_type)",
        "dim_bedrooms": """SELECT bedrooms, CASE bedrooms WHEN 0 THEN 'Studio' WHEN 5 THEN '5 or more'
                                 ELSE bedrooms::VARCHAR END AS bedroom_label FROM range(0, 6) t(bedrooms)""",
        "dim_band": """SELECT DISTINCT size_band(sqft) AS band FROM range(100, 4000, 100) t(sqft) UNION ALL SELECT 'any'""",
        "area_score": """SELECT k.area_key, k.home_type, s.score, s.rank, s.rank_p05, s.rank_p95, s.rank_6m_earlier,
                                k.gross_yield_pct,
                                k.price_growth_pct, k.rent_growth_pct, k.sales, k.volatility_pct, c.cluster_name
                         FROM area_kpi k LEFT JOIN score_area s USING (area_key, home_type)
                         LEFT JOIN cluster_area c USING (area_key, home_type) WHERE k.sales >= 30""",
        "forecast_line": """
            SELECT metric, series, month, value AS actual, NULL::DOUBLE AS forecast, NULL::DOUBLE AS low_80,
                   NULL::DOUBLE AS high_80 FROM (
              SELECT 'Sale price per sq ft' AS metric, 'Dubai apartments' AS series, month, median_psf AS value
              FROM sales_market_month WHERE home_type='Apartment' AND month >= DATE '2019-01-01'
              UNION ALL SELECT 'Annual rent', 'Dubai apartments', month, median_rent FROM rent_market_month
              WHERE home_type='Apartment' AND month >= DATE '2019-01-01' AND month <= (SELECT as_of_month FROM config))
            UNION ALL SELECT CASE metric WHEN 'sale_psf' THEN 'Sale price per sq ft' ELSE 'Annual rent' END,
                   series, CAST(target AS DATE), NULL, forecast, low_80, high_80 FROM forecast_output""",
        "forecast_test": """SELECT CASE metric WHEN 'sale_psf' THEN 'Sale price per sq ft' ELSE 'Annual rent' END AS metric,
                                   series, horizon, model, test_mae, naive_test_mae, test_mape,
                                   CASE WHEN reliable THEN 'Published' ELSE 'Not reliable' END AS verdict
                            FROM forecast_selection""",
    }
    for name, sql in tables.items():
        con.execute(f"COPY ({sql}) TO '{(POWERBI / (name + '.parquet')).as_posix()}' (FORMAT parquet)")
    # ranking sensitivity: the weight scenarios plus the six-month window shift, in one table
    sensitivity = records(con, "SELECT scenario, spearman, max_rank_move FROM score_sensitivity", digits=3)
    sensitivity += [{"scenario": f"Window 6 months earlier ({home.lower()}s)", "spearman": value, "max_rank_move": None}
                    for home, value in time_stability(con).items()]
    frame = pd.DataFrame(sensitivity).astype({"max_rank_move": "Int64", "spearman": "float64"})
    con.execute(f"COPY (SELECT * FROM frame) TO '{(POWERBI / 'score_sensitivity.parquet').as_posix()}' (FORMAT parquet)")


def run(database: Path = DATABASE) -> None:
    with duckdb.connect(str(database), read_only=True) as con:
        web(con)
        powerbi(con)


if __name__ == "__main__":
    run()
    for path in sorted(WEB.glob("*")) + sorted(GEOGRAPHY.glob("*")) + sorted(POWERBI.glob("*")):
        print(f"{path.relative_to(ROOT).as_posix()}: {path.stat().st_size / 1e6:.2f} MB")
