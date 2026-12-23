# Final Self-Review

Date: 24 December 2026. This is a **self-review** by the AI assistant that built the project, not an independent audit.

**Overall: 7.5 / 10** (simple average of 13 categories). **The 9.5 target is not met.**

| # | Category | Score | Evidence | What holds it back |
|---:|---|---:|---|---|
| 1 | Data authenticity and provenance | 7.5 | Real register records; download manifest with SHA-256; sources and licences listed | Republished copies; official files unreachable; official licence text not read |
| 2 | Volume and historical coverage | 9 | 1.40m sales records, 8.96m rent contracts | Sales thin before 2009, rents before 2012 |
| 3 | Data engineering architecture | 8.5 | One command rebuilds from raw files; layered DuckDB; raw files untouched | Full reload only; reporting month set by hand |
| 4 | SQL quality | 8.5 | Seven SQL files, shared configuration, rule tests, agreement with pandas | No linting or performance review |
| 5 | Data quality and validation | 8 | Quarantine with reasons; 40 tests; two publishers within 3.2% per month | Rent has no contract ID; some mix-driven outliers are not flagged in the dashboard |
| 6 | Statistical analysis | 8 | Effect sizes, confidence intervals, stated limits | No multiple-testing correction; limited regression diagnostics |
| 7 | Investment methodology | 7.5 | Sensitivity, rank ranges, no zero-filling | Ranks move with the time window (0.75 apartments, 0.49 villas); most areas lack data |
| 8 | Machine learning validity | 7.5 | Chronological splits, baselines, unreliable forecasts withheld | 33 of 40 tests failed; weak clusters; one acceptance rule added after first results |
| 9 | Power BI quality | 3 | Project files pass Microsoft schemas; card values recomputed from its data | **Never opened in Power BI Desktop**; DAX and layout unverified; no screenshots |
| 10 | Web dashboard quality | 8.5 | 8 pages at two widths with no load failures or overflow; filters, search, sliders, table and map tooltip exercised | One browser only; no accessibility audit; map opens zoomed out; not deployed |
| 11 | Documentation | 8.5 | Requirements, methods, dictionary, findings, business report, README, slides | Some field meanings unconfirmed by the publishers |
| 12 | Reproducibility | 8 | Full pipeline rerun from raw; fresh Python environment ran notebooks, tests and slides | No fresh clone with a new download; web install not tested from clean; a later download changes figures |
| 13 | GitHub presentation | 5 | README, licence, ignore rules; a trial listing is about 4 MB | No repository or remote yet; no Power BI screenshots |

## To raise the score

| Priority | Action | Who | Affects |
|---:|---|---|---|
| 1 | Open the Power BI project, refresh, compare the check values, add screenshots | Owner, with fixes by the assistant | 9, 13 |
| 2 | Create the GitHub repository | Owner approval needed | 13 |
| 3 | Download the official DLD files | Owner (sign-in or CAPTCHA) | 1 |
| 4 | Clean-clone rebuild, other browsers, accessibility check | Assistant | 10, 12 |

Even with these, limits in the data itself (no floor or view, no service charges, short stable history) keep the analytical categories below 10.
