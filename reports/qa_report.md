# QA report: redesign

Date: 24 December 2026. Tested by the AI assistant that built it, not by an independent reviewer.

## Result

| Product | State |
|---|---|
| Presentation | Built and tested in headless Edge |
| Web dashboard | Built and tested in headless Edge |
| Power BI | Opened, refreshed, saved and reopened in Power BI Desktop 2.161 |
| Interactive map (dashboard and slides) | Works with an internet connection for the background |

## Tested

**Data and code**
- 53 automated tests pass (`python -m pytest`), including agreement between pandas, SQL and the exported files, map classes and coordinates, and static Power BI checks.
- Headline figures recomputed from the Power BI Parquet tables, following the DAX definitions in SQL, match the dashboard data for all homes, apartments and villas.
- TypeScript compiles for both web applications.

**Power BI Desktop**
- Cold open of the saved project: all 11 tables loaded, 12 relationships ready, no warnings.
- Rows, non-blank values and totals of every column equal the Parquet files (106 comparisons).
- All 30 measures return a value. Area sales, price, price per sq ft, rent and yield equal the website.
- Six filters give the same counts as SQL (run as DAX filters).
- All seven pages captured with data: [screenshots](../visuals/powerbi/).
- Found and fixed there: two measure names that collided with columns; a DAX variable named like a function; maps with no colour scale; a forecast chart that averaged rents with prices; cut-off slicers; a doubled "bn" on an axis.

**Web dashboard**
- 8 pages at 1366 px and 390 px: no console errors, failed loads or sideways overflow.
- Table filter, home type buttons, area search, map tooltip, map click, area panel, link to one area (`?area=`), score weight sliders.
- The only outside requests are to the map background service.

**Presentation**
- All 20 slides at 1280 x 720: nothing spills outside the slide (full-screen photographs are meant to).
- Arrow keys, Home, slide menu, on-screen next button, map click and area panel, 20 pages in print mode.
- Phone width: no sideways overflow. Reduced motion: figures appear without animation.

**Map**
- 89 administrative boundaries, 19 residential outlines (dashed), 27 location points (rings); 58 areas listed as not mapped.
- Shapes cover 82.7% of sales in the last 12 months.

**Photographs**
- 12 Wikimedia Commons pictures under CC0, CC BY or CC BY-SA, each credited.
- Eight have camera coordinates inside or within 0.2 km of the area they show. One area picture has no coordinates (Jumeirah Lakes Towers) and three are city views; those rely on the Commons title and category.

**Accessibility (partial)**
- Text colour pairs measured at 4.69:1 or better.
- Blue and orange stay distinct under simulated colour blindness.

## Not verified

- **Power BI:** clicking through slicers and cross-filtering, the Power BI service, mobile layout, printing and export.
- Browsers other than Edge (Chromium); real phones or tablets.
- Full screen, touch swipe and a projector at another aspect ratio.
- Screen reader or keyboard-only audit.
- A rebuild from a fresh clone with a new data download.
- Hosting on a public server.

## Known limitations

- Villa orange is 2.88:1 against white, slightly under the 3:1 guideline for chart marks. It is the project's existing colour. Legends and hover values identify the series, and dashboard charts offer a table.
- The map background comes from the free OpenFreeMap service, which gives no uptime guarantee. Without it the shapes draw on a plain background.
- No suitable verified photograph was found for several ranked areas, including Jumeirah Village Triangle, Down Town Jabal Ali, International City Phase 3 and Jumeirah Village Circle. The area comparison shows the best-ranked areas that do have one, not the top four.
- The Power BI project needs the Parquet files written by the pipeline; they are not in the repository. On a new computer it shows "no data" warnings until it is refreshed and saved once.
- Some Power BI tables show raw column names, and the rent-by-bedrooms table has a blank row for records without a bedroom count.
- No `.pbix` file is supplied.
