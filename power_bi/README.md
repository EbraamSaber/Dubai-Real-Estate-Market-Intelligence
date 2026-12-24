# Power BI report

**Status: not validated in Power BI Desktop.** The report has never been loaded or drawn there, and its DAX has not been run.

| Checked | How |
|---|---|
| Project files | 85 files pass Microsoft's published JSON schemas |
| Internal consistency | `tests/test_powerbi.py`: every visual field exists in the model, relationships join real columns, visuals fit the page, map and picture files exist |
| Data behind the report | Headline figures recomputed in SQL from the model's Parquet files match the dashboard (all homes, apartments, villas) |
| **Not checked** | Opening the project, refresh, DAX results, page layout, theme, shape maps, slicers, cross-filtering |

On 24 December 2026, Power BI Desktop 2.161 was started with the project but showed a blank report with no tables; it was then closed before the File > Open route could be completed. The cause is not known.

## Open it

1. In Power BI Desktop, go to **File > Options and settings > Options > Preview features**. If **Power BI Project (.pbip) save option** or **enhanced report format (PBIR)** are listed, enable them and restart.
2. **File > Open report > Browse this device**, then choose `power_bi/Dubai_Real_Estate.pbip`.
3. If the folder has moved, or on another computer, open **Transform data > Edit parameters > DataFolder** and point it at `data/processed/powerbi`. Those files are written by the pipeline and are not in the repository.
4. Select **Refresh**. The data is not stored in the project files.
5. To keep a single file, use **File > Save as > .pbix**.

No `.pbix` is supplied, because one can only be produced by Power BI Desktop.

## Check the numbers

With no slicers selected, December 2025 to November 2026:

| Measure | Expected | Where |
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

If all match and every page draws, record the date here and change the status. If something differs or shows an error, note the page and the message.

## Pages

Market Overview, Sales Analysis, Rental Analysis, Investment Opportunities, Geographic Analysis, Forecasts, Methodology & Data Quality. Measures are listed in [measures.md](measures.md).

The Geographic Analysis page uses two **Shape map** visuals with the verified area shapes (`dubai_areas.json`, matched on the area name). Points are left out, because a point is not a boundary. If a map stays empty: select it, open **Format > Map settings**, choose **Custom map**, add `Dubai_Real_Estate.Report/StaticResources/RegisteredResources/dubai_areas.json`, and check that `dim_area[area]` is in **Location**.

## Theme

[theme/DubaiPremium.json](theme/DubaiPremium.json) holds the colours and fonts shared with the dashboard and slides. It is already attached to the report; for another report use **View > Themes > Browse for themes**.

## Regenerating

`python power_bi/build_pbip.py` rewrites the report definition. **It overwrites edits made in Power BI Desktop**, so save a copy first. It is deliberately not part of the pipeline.
