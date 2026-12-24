# Dubai Real Estate Market Intelligence

**Developed by Ebraam Saber**

An end-to-end analysis of Dubai's **residential** property market: from raw registration records to a SQL layer, statistics, forecasting tests, an area ranking, a Power BI report and a web dashboard.

![Market overview page](visuals/dashboard/desktop_overview.png)

## Business problem

A buyer or developer comparing Dubai areas has price, rent, activity and risk scattered across large raw registers. The project answers: where are prices and rents moving, which areas yield more, how firm is any ranking, and what can honestly be forecast?

## Objectives

1. Build a reproducible residential dataset from registration records.
2. Measure prices, rents, gross yield, growth and activity by area and home type.
3. Rank areas with a transparent score and show how sensitive the ranking is.
4. Forecast only where backtests justify it.

## Headline results

Twelve months to November 2026 against the twelve before:

| Measure | Value | Change |
|---|---:|---:|
| Home sales | 142,101 | -20% |
| Sales value | AED 288.8bn | -24% |
| Median sale price | AED 1.30m | -5% |
| Apartment price per sq ft | AED 1,717 | +0.5% |
| Median annual rent | AED 65,000 | +3% |
| Gross rental yield (before costs) | 6.49% | |
| Off-plan share of sales | 73.7% | from 71.5% |

Full discussion: [reports/final_business_report.md](reports/final_business_report.md). Slide deck: download [the HTML presentation](presentation/dist/Dubai_Real_Estate_Market_Intelligence.html) and open it in a browser (arrow keys, click or swipe to move; F for full screen). See [presentation/README.md](presentation/README.md).

## Data sources

| Data | Source | Licence as stated by the publisher |
|---|---|---|
| Sales (primary) | [dubairealestatedata](https://huggingface.co/datasets/dubairealestatedata/dubai-real-estate-sales-transactions) | Dubai Open Data Licence |
| Rents, sales cross-check | [datadubai.ae](https://datadubai.ae/transactions/) | CC BY 4.0 |
| Area boundaries and outlines | [OpenStreetMap](https://www.openstreetmap.org/copyright) | ODbL |
| Basemap | [OpenFreeMap](https://openfreemap.org) (OpenMapTiles, OpenStreetMap data) | Free with attribution |
| Photographs | [Wikimedia Commons](https://commons.wikimedia.org) | CC0, CC BY or CC BY-SA, listed in [shared/assets/images.json](shared/assets/images.json) |

Both transaction sources are independent republications of Dubai Land Department records. The official bulk files could not be reached, and access controls were not bypassed. The official licence text has not been read. Raw data is not included in this repository. Nothing here is endorsed by any government body.

## Coverage

- **Sales:** 1,397,311 records from 1975 to 14 December 2026; 1,126,099 classified as homes.
- **Rents:** 8,958,576 contracts from 2010; 5,925,786 classified as homes.
- **Areas:** 193 areas. 89 have an OpenStreetMap boundary and 19 a residential outline (shapes cover 82.7% of the last year's sales), 27 have a location point only and 58 are not mapped.
- **Homes:** apartments and villas. Villas may include townhouses. Commercial property, land, hotel units and labour camps are excluded.

## Architecture

```mermaid
flowchart LR
    A[Publisher files] --> B[Raw store<br/>SHA-256 manifest]
    B --> C[DuckDB SQL<br/>staging, rules, facts, KPIs]
    C --> D[Python<br/>statistics, score, clustering, forecasts]
    C --> E[Power BI project]
    D --> E
    C --> F[shared/data and shared/geography]
    D --> F
    F --> G[Web dashboard]
    F --> H[HTML presentation]
```

## Stack

Python 3.13, DuckDB, pandas, statsmodels, scikit-learn, XGBoost (SHAP contributions), Shapely; Power BI (PBIP); React, TypeScript, Next.js, Vite, Tailwind CSS, ECharts, MapLibre.

## Engineering workflow

- One command rebuilds the results from raw files; raw files are never modified.
- Questionable records are quarantined or excluded with a stated reason, not edited.
- Tests cover ingestion, SQL rules, models, and agreement between pandas, SQL and the web export.
- Method choices made after seeing data are logged in [reports/decisions_log.md](reports/decisions_log.md).

## Methodology

See [methodology](reports/methodology.md), [KPI definitions](reports/kpi_definitions.md), [data dictionary](reports/data_dictionary.md), [data quality](reports/data_quality_report.md) and [score framework](reports/investment_score_framework.md).

The Opportunity Score weights price growth 30%, yield 25%, rent growth 20%, activity 15% and stability 10%. These are assumptions.

## Statistical findings

- Apartment areas yield more than villa areas (median 6.9% against 5.0%).
- Off-plan apartments cost about 38% more per sq ft than ready ones in the same area and bedroom group.
- Areas with higher prices per sq ft tend to yield less (rank correlation -0.73).
- Rent growth and price growth across areas show no clear link (-0.06).

Details: [reports/statistical_findings.md](reports/statistical_findings.md).

## Machine learning results

- **Forecasting:** 7 of 40 tests passed. The market-level sale price per sq ft did not beat "no change".
- **Clustering:** three apartment profiles with weak separation (silhouette 0.23).
- **Property price prediction:** not attempted; floor, view, condition and unit identity are missing.

Details: [reports/model_evaluation.md](reports/model_evaluation.md).

## Screenshots

| Investment opportunities | Forecast and risk |
|---|---|
| ![Investment page](visuals/dashboard/desktop_investment.png) | ![Forecast page](visuals/dashboard/desktop_forecast.png) |

| Power BI: market overview | Power BI: geography |
|---|---|
| ![Power BI overview](visuals/powerbi/1_market_overview.png) | ![Power BI geography](visuals/powerbi/5_geography.png) |

The Power BI project was checked in Power BI Desktop. It needs one refresh and save on a new computer; see [power_bi/README.md](power_bi/README.md). What was tested across all products is in [reports/qa_report.md](reports/qa_report.md).

## Install and reproduce

Requires Python 3.13 and Node 22.

```bash
python -m venv .venv
.venv/Scripts/activate            # Linux or macOS: source .venv/bin/activate
pip install -r requirements.txt
python src/run_pipeline.py --download   # about 45 minutes after the download
python -m pytest
python notebooks/build_notebooks.py       # optional: re-run the notebooks
npm ci                                 # web dashboard and presentation together
npm run web:build && npm run web:serve # dashboard at http://localhost:3000
npm run deck:build                     # presentation/dist/*.html
python power_bi/build_pbip.py          # optional; overwrites edits made in Power BI Desktop
```

A later download brings newer and revised records, so figures will differ from those above. The reporting month is set in the SQL configuration and does not move by itself.

## Repository layout

| Folder | Contents |
|---|---|
| `src/` | Ingestion, pipeline, analysis, models, validation |
| `sql/` | Schema, cleaning rules, KPI and analysis queries |
| `notebooks/` | Seven executed analysis notebooks |
| `reports/` | Requirements, methods, findings, business report |
| `power_bi/` | Power BI project and measures |
| `web_dashboard/` | Web application |
| `presentation/` | Slide deck (React, built to one HTML file) |
| `shared/` | Design tokens, components, exported data, map geography and photographs used by the products |
| `tests/` | Automated tests |
| `visuals/` | Charts and screenshots |

## Limitations

- Republished data; two sales publishers agree closely but copy the same register.
- Rent records have no contract ID and are dated by lease start.
- Villa size records changed basis in 2026.
- Gross yield ignores service charges, vacancy, financing and fees.
- Villa rankings are unstable; townhouses are not separated.
- Associations are not causes, and past performance does not guarantee returns.

## Future improvements

1. Replace republished files with official downloads.
2. Give the Power BI tables readable column headings and click-test slicers and cross-filtering.
3. Add service charges to estimate net yield.
4. Add project supply and handover dates.
5. Re-test forecasts as new months arrive.

## Licence

The code is under the [MIT licence](LICENSE). It does not cover third-party data or anything derived from it.
