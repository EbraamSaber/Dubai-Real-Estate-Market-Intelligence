# Power BI report

**Status: generated, not yet opened or validated in Power BI Desktop.** The project files pass Microsoft's published JSON schemas. `model.bim` and the DAX have not been run.

## Open it

1. In Power BI Desktop, enable **File > Options and settings > Options > Preview features > Power BI Project (.pbip) save option** and the enhanced report format (PBIR), if they are listed. Restart if asked.
2. Open `power_bi/Dubai_Real_Estate.pbip`.
3. If the folder has moved, edit **Transform data > Edit parameters > DataFolder** to point at `data/processed/powerbi`.
4. Select **Refresh**. The data is not stored in the project files.
5. To keep a single file, use **File > Save as > .pbix**.

## Check the numbers

With no slicers selected, the cards should show these values for December 2025 to November 2026. They were computed from the same Parquet files the model loads.

| Card | Expected |
|---|---:|
| Sales (12M) | 142,101 |
| Sales Value (12M) | AED 288.8 billion |
| Median Sale Price (12M) | AED 1,304,777 |
| Median Price per Sq Ft (12M) | AED 1,720 |
| Off-plan Share (12M) | 73.7% |
| Rent Contracts (12M) | 596,483 |
| Median Annual Rent (12M) | AED 65,000 |
| Gross Rental Yield (12M), all homes | 6.49% |
| Gross Rental Yield (12M), apartments | 6.67% |
| Gross Rental Yield (12M), villas | 4.98% |

If all match, record the date here and change the status line. If any differ, or a page shows an error, note the card and the message.

## Pages

Market Overview, Sales Analysis, Rental Analysis, Investment Intelligence, Forecasting & Insights, Data Quality & Methodology. Measures are listed in [measures.md](measures.md).

## Regenerating

`python power_bi/build_pbip.py` rewrites the report definition. **It overwrites edits made in Power BI Desktop**, so save a copy first. It is deliberately not part of the pipeline.
