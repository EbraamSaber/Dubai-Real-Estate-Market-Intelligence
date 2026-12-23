"""Measure data quality on the full data and write reports/data_quality_report.md."""
from __future__ import annotations

from pathlib import Path

import duckdb
import pandas as pd

ROOT = Path(__file__).resolve().parents[2]
DATABASE = ROOT / "data" / "processed" / "dubai.duckdb"


def markdown(frame: pd.DataFrame) -> str:
    def cell(value):
        if pd.isna(value):
            return ""
        if isinstance(value, float):
            return f"{value:,.0f}" if value.is_integer() or abs(value) >= 1000 else f"{value:,.2f}"
        if isinstance(value, int):
            return f"{value:,}"
        return str(value)
    lines = ["| " + " | ".join(frame.columns) + " |", "|" + "---|" * len(frame.columns)]
    lines += ["| " + " | ".join(cell(v) for v in row) + " |" for row in frame.astype(object).values]
    return "\n".join(lines)


SECTIONS = [
    ("Sales: what happened to every row", """
        SELECT scope_status AS status, count(*) AS rows,
               round(100.0 * count(*) / sum(count(*)) OVER (), 1) AS pct
        FROM sale_classified GROUP BY 1 ORDER BY 2 DESC"""),
    ("Rents: what happened to every row", """
        SELECT scope_status AS status, count(*) AS rows,
               round(100.0 * count(*) / sum(count(*)) OVER (), 1) AS pct
        FROM rent_classified GROUP BY 1 ORDER BY 2 DESC"""),
    ("Quarantined rent types", """
        SELECT coalesce(ptype, '(blank)') AS type, count(*) AS rows FROM rent_classified
        WHERE scope_status = 'quarantine' GROUP BY 1 ORDER BY 2 DESC LIMIT 8"""),
    ("Residential homes: missing values (%)", """
        SELECT 'sales' AS source,
               round(100.0 * avg((area_key IS NULL)::INT), 2) AS area,
               round(100.0 * avg((bedrooms IS NULL)::INT), 2) AS bedrooms,
               round(100.0 * avg((sqft IS NULL)::INT), 2) AS size,
               round(100.0 * avg((NOT price_ok)::INT), 2) AS price_flagged
        FROM fact_sale
        UNION ALL
        SELECT 'rents', round(100.0 * avg((area_key IS NULL)::INT), 2),
               round(100.0 * avg((bedrooms IS NULL)::INT), 2),
               round(100.0 * avg((sqft IS NULL)::INT), 2),
               round(100.0 * avg((NOT rent_ok)::INT), 2)
        FROM fact_rent"""),
    ("Duplicates", """
        SELECT 'sales: repeated transaction_id' AS check_name,
               count(*) - count(DISTINCT transaction_id) AS rows FROM sale_classified
        UNION ALL
        SELECT 'rents: identical residential rows (no contract ID exists)',
               (SELECT count(*) FROM rent_classified WHERE scope_status='home')
             - (SELECT count(*) FROM (SELECT DISTINCT * FROM rent_classified WHERE scope_status='home'))"""),
    ("Effect of identical rent rows on the median (last 12 months)", """
        WITH h AS (SELECT * FROM rent_classified, config WHERE scope_status='home'
                   AND month > as_of_month - INTERVAL 12 MONTH AND month <= as_of_month)
        SELECT 'all rows' AS version, count(*) AS rows, median(annual_aed) AS median_rent FROM h
        UNION ALL
        SELECT 'identical rows removed', count(*), median(annual_aed) FROM (SELECT DISTINCT * FROM h)"""),
    ("Values outside plausible limits (kept in counts, left out of medians)", """
        SELECT 'rent below AED 10,000' AS rule, count(*) AS rows FROM fact_rent WHERE annual_aed < 10000
        UNION ALL SELECT 'rent above AED 3,000,000', count(*) FROM fact_rent WHERE annual_aed > 3000000
        UNION ALL SELECT 'sale price flagged by publisher', count(*) FROM fact_sale WHERE NOT price_ok
        UNION ALL SELECT 'sale size or price per sq ft flagged', count(*) FROM fact_sale WHERE price_ok AND NOT psf_ok"""),
    ("Effect of cleaning on the sale price distribution (last 12 months, AED)", """
        WITH h AS (SELECT * FROM fact_sale, config
                   WHERE month > as_of_month - INTERVAL 12 MONTH AND month <= as_of_month)
        SELECT 'all homes' AS version, count(*) AS rows, quantile_cont(price_aed, 0.01) AS p01,
               median(price_aed) AS median, quantile_cont(price_aed, 0.99) AS p99 FROM h
        UNION ALL
        SELECT 'price rules applied', count(*), quantile_cont(price_aed, 0.01), median(price_aed),
               quantile_cont(price_aed, 0.99) FROM h WHERE price_ok"""),
    ("Cross-check of the two sales publishers (residential homes)", """
        WITH a AS (SELECT month, count(*) AS primary_source FROM fact_sale GROUP BY 1),
        b AS (SELECT month, count(*) AS second_source FROM stg_sale_check
              WHERE type='S' AND usage='Residential' AND coalesce(ptype,'') <> 'Land'
                AND (subtype IN ('Flat','Villa','Stacked Townhouses') OR ptype='Villa') GROUP BY 1)
        SELECT strftime(month, '%Y-%m') AS month, primary_source, second_source,
               round(100.0 * (primary_source - second_source) / second_source, 1) AS difference_pct
        FROM a JOIN b USING (month), config
        WHERE month > as_of_month - INTERVAL 12 MONTH AND month <= as_of_month ORDER BY 1"""),
    ("Coverage of residential homes by year", """
        WITH s AS (SELECT year(month) AS year, count(*) AS sales FROM fact_sale GROUP BY 1),
             r AS (SELECT year(month) AS year, count(*) AS rent_contracts FROM fact_rent GROUP BY 1)
        SELECT CAST(year AS VARCHAR) AS year, sales, rent_contracts
        FROM s FULL JOIN r USING (year) ORDER BY 1"""),
]

NOTES = """## Exclusions and rules

- Only residential apartments and villas are analysed. Land, offices, shops, hotel units, labour camps and whole buildings are excluded.
- Rent contracts covering several units are excluded, because one amount cannot be assigned to one home.
- Unverifiable types are quarantined, not guessed.
- Outliers are not deleted. Flagged values stay in counts and are left out of the medians they would distort.

## Known weaknesses

- **Villa size basis changed.** Median recorded villa size fell from about 220-240 sq m to about 175 sq m in 2026 as the export format changed. Villa price per sq ft is not comparable across years.
- **No rent contract ID.** Identical rows cannot be proven to be duplicates. Removing them is tested above.
- **Rent dates are lease start dates**, not registration dates.
- **Both sales publishers copy the same register**, so agreement between them does not prove correctness.
- **December 2026 is incomplete** and is left out of all windows and trends.
"""


def run(database: Path = DATABASE) -> str:
    parts = ["# Data Quality Report", "",
             "Generated by `src/validation/quality.py` from the full data retrieved on 24 December 2026.", ""]
    with duckdb.connect(str(database), read_only=True) as con:
        for title, query in SECTIONS:
            frame = con.execute(query).df()
            parts += [f"## {title}", "", markdown(frame), ""]
    text = "\n".join(parts + [NOTES])
    (ROOT / "reports" / "data_quality_report.md").write_text(text, encoding="utf-8")
    return text


if __name__ == "__main__":
    print(run())
