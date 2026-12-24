# Methodology

## Pipeline

`python src/run_pipeline.py` rebuilds everything from the raw files (about 45 minutes, mostly forecast backtests).

| Step | Script | Output |
|---|---|---|
| Download | `src/data_ingestion/download.py` | Raw files and a manifest with SHA-256 checksums |
| Decode | `src/preprocessing/decode_monthly.py` | One Parquet file per month |
| SQL layers | `sql/*.sql` via `src/analytics/build.py` | Staging, classification, facts, KPIs in DuckDB |
| Score | `src/analytics/score.py` | Scores and sensitivity |
| Clustering | `src/modeling/clustering.py` | Profiles and method comparison |
| Forecasting | `src/modeling/forecasting.py` | Backtests, verdicts, published forecasts |
| Statistics | `src/analytics/statistics_tests.py` | Tests, regression, seasonality, unusual months |
| Map | `src/geospatial/boundaries.py` | 108 of 193 areas with a shape (89 boundaries, 19 residential outlines), 82.7% of sales; 27 more as points |
| Quality | `src/validation/quality.py` | `data_quality_report.md` |
| Export | `src/analytics/export.py` | Web JSON and Power BI Parquet |

## Windows

All "last 12 months" figures run from December 2025 to November 2026. December 2026 is incomplete and excluded.

## Residential rules

| Data | Home when | Quarantined | Excluded |
|---|---|---|---|
| Sales | Residential, and a flat, stacked townhouse or villa (including the 2026 "Building / Villa" format); never land | Blank subtype that cannot be verified | Everything else |
| Rents | Residential flat, studio or villa, one unit per contract | Complex villas, penthouses, Arabian houses, villa addenda, blank usage or type | Everything else, including multi-unit contracts and labour camps |

## Choices made after inspecting the data

| Choice | Reason |
|---|---|
| Yield uses ready sales only | Off-plan homes cannot be rented; mixing them produced a false 23% yield in one area |
| Price growth compares by bedrooms and ready or off-plan status | A new off-plan project produced a false -77% change |
| Villa growth uses price, not price per sq ft | Villa size basis changed in 2026 |
| Forecasts need a typical miss of 10% or less and must lie inside their own range | One model published a value outside its range |

The last rule was added after seeing first results. It only removes forecasts.

## Statistics

Mann-Whitney and Wilcoxon tests for group differences, bootstrap 95% intervals, Spearman correlation, OLS with month and area effects, STL decomposition and robust z-scores. Results: [statistical_findings.md](statistical_findings.md). With very large samples small p-values are expected, so effect sizes matter more.

## Geography

Area names are matched to OpenStreetMap names after normalising case, punctuation, "First" to "1" and a leading "Al". No coordinates or shapes are invented. Unmatched areas stay in tables.

## Shared definitions

KPI formulas are in [kpi_definitions.md](kpi_definitions.md).
