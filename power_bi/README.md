# Power BI report

**Status: opened, refreshed and checked in Power BI Desktop 2.161 on 24 December 2026.** All seven pages draw with data.

![Market Overview page](../visuals/powerbi/1_market_overview.png)

Other pages: [Sales](../visuals/powerbi/2_sales.png), [Rental](../visuals/powerbi/3_rental.png), [Investment](../visuals/powerbi/4_investment.png), [Geography](../visuals/powerbi/5_geography.png), [Forecasts](../visuals/powerbi/6_forecasts.png), [Methodology](../visuals/powerbi/7_methodology.png).

## Open it on a new computer

The repository holds the report and the model, **not the data**. Until you refresh and save once, Power BI shows two warnings ("relationships ... need to be refreshed manually" and "tables have incomplete or no data") and the pages are empty. This is expected.

1. Run the data pipeline, which writes `data/processed/powerbi/*.parquet`.
2. Open `power_bi/Dubai_Real_Estate.pbip` in Power BI Desktop.
3. If the project is not at its original path, open **Transform data > Edit parameters > DataFolder** and point it at your `data/processed/powerbi`.
4. Select **Refresh** and wait for it to finish (about two minutes on the machine used here).
5. **Save** (Ctrl+S). This writes the data to `.pbi/cache.abf`, so later openings have data and no warnings.

`.pbi/` is excluded from Git because the cache holds row-level data. No `.pbix` is supplied; use **File > Save as** if you want one file.

## What was checked in Desktop

| Check | Result |
|---|---|
| Tables | 11 of 11 loaded. Rows, non-blank values and totals equal the Parquet files (106 comparisons) |
| Relationships | 12 of 12 active, many-to-one, single direction, no errors |
| Measures | All 30 return a value with no filter |
| Area figures | Sales, price, price per sq ft, rent and yield equal the website for every area compared |
| Filters | Home type, area, bedrooms, ready status, year and rent bedrooms give the same counts as SQL. These were run as DAX filters, not by clicking each slicer |
| Reopen | After saving, closing and reopening: no warnings and no refresh needed |

Not checked: publishing to the Power BI service, the mobile layout, printing and export, and clicking through cross-filtering between visuals.

## Check the numbers

With no slicers selected, December 2025 to November 2026:

| Measure | Value | Where |
|---|---:|---|
| Sales (12M) | 142,101 | Market Overview |
| Sales Value (12M) | AED 288.8 billion | Market Overview |
| Median Sale Price (12M) | AED 1,304,777 | Market Overview |
| Median Annual Rent (12M) | AED 65,000 | Market Overview, Rental |
| Gross Rental Yield (12M) | 6.49% (apartments 6.67%, villas 4.98%) | Market Overview, Rental |
| Off-plan Share (12M) | 73.7% | Market Overview |
| Rent Contracts (12M) | 596,483 | Rental |
| Map coverage | 89 boundary, 19 outline, 27 point, 58 unmapped | Methodology |
| Top apartment score | Jumeirah Village Triangle, 75.3 | Investment |

## Pages and design

Market Overview, Sales Analysis, Rental Analysis, Investment Opportunities, Geographic Analysis, Forecasts, Methodology & Data Quality. Measures are listed in [measures.md](measures.md).

Each page uses a credited Dubai photograph as its full background, darkened enough for the text to stay readable, with translucent panels over it. The theme is [theme/DubaiPremium.json](theme/DubaiPremium.json).

The Geographic Analysis page uses two **Shape map** visuals with the verified area shapes (`dubai_areas.json`, matched on the area name). Darker blue is higher; grey shapes have too little data. Points are left out, because a point is not a boundary.

The Forecasts page opens on annual rent for Dubai apartments. Its chart averages whatever is selected, so choose one measure and one series.

## Regenerating

`python power_bi/build_pbip.py` rewrites the report pages, theme and pictures. **It overwrites page edits made in Power BI Desktop**, so save a copy first. It is deliberately not part of the pipeline.

The model is now stored the way Desktop saved it (`SemanticModel/definition/`, TMDL), and the script leaves it alone. To regenerate the model from the script, delete that folder first, then refresh and save in Desktop. `tests/test_powerbi.py` checks that the saved model and the script still have the same tables, columns, measures and relationships. It does not compare DAX text.
