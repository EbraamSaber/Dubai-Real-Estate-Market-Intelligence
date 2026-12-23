# Architecture and Roadmap

## Data flow

```text
Sources (dated, checksummed)
   |
data/raw            untouched files + manifest
   |
DuckDB: staging     typed, decoded, residential filter, quality flags, quarantine
   |
DuckDB: analytics   fact_sale, fact_rent, dim_date, dim_area, dim_home_type, dim_project
   |
data/processed      Parquet and summary tables
   |
   +-- notebooks    analysis, statistics, clustering, forecasting
   +-- Power BI     semantic model and report (PBIP)
   +-- web app      Next.js reading precomputed summaries
   +-- reports      business report and HTML presentation
```

Sales and rent facts are **not** joined row to row. They meet only through shared dimensions (date, area, home type, bedrooms, size band).

## Design choices

| Choice | Reason |
|---|---|
| DuckDB and Parquet | Millions of rows on one machine, no server |
| SQL files hold business rules | One place for filters and KPIs |
| Precomputed summaries for the web app | Fast, and no raw records published. FastAPI only if live queries are needed |
| Source adapters per publisher | Official files can replace third-party files without rewriting analysis |
| PBIP for Power BI | Text files that can be versioned. Power BI Desktop is installed; opening and refreshing the report needs the owner |

## Environment found

Windows 11; Python 3.13.14; Node 22.20.0; npm 11.0.0; Git 2.47.1; Power BI Desktop 2.161 (Store); 84 GB free on drive E. Library versions will be chosen and pinned at the start of Phase 2.

## Roadmap

| Phase | Output | Gate |
|---|---|---|
| 1 Planning | These documents | Owner approval (now) |
| 2 Acquisition | Raw files, manifest, full profile, final dictionary | Coverage and licences checked |
| 3 Engineering | Pipeline, DuckDB, SQL, tests | Clean rerun, tests pass |
| 4 Analysis | Quality report, notebooks, statistics | Residential-only verified |
| 5 Investment and ML | Yield, score, clusters, forecast decision | Sensitivity and validation recorded |
| 6 Power BI | Model, measures, five pages | KPIs reconciled |
| 7 Web app | Eight pages with maps and filters | Behaviour and layout tested |
| 8 Delivery | Final report, README, self-review, **HTML presentation** | Success criteria met |

The HTML presentation is built last, from verified results only.
