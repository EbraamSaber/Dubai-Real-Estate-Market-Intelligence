# Shared system

One source for the dashboard, the presentation and (for geography, colours and photographs) the Power BI builder.

| Folder or file | Contents | Written by |
|---|---|---|
| `data/` | Headline, area, series, forecast and insight figures | `src/analytics/export.py` |
| `geography/areas.geojson` | Area shapes and points, each labelled `boundary`, `outline` or `point` | `src/analytics/export.py` |
| `design/` | Colour and type tokens, component styles, chart theme | by hand |
| `components/` | KPI card, chart, map, area panel | by hand |
| `lib/` | Number formats and data types | by hand |
| `kpis.json` | KPI definitions shown in the dashboard | by hand |
| `assets/selection.json` | Which photographs to use and what each shows | by hand |
| `assets/images/`, `assets/images.json` | Resized photographs with author, licence, source and location check | `assets/build_images.py` |

## Colours

Navy `#0f2438`, cream `#f8f7f3`, gold `#c9a45c`, apartments blue `#257de0`, villas orange `#f47230`. The Power BI theme in `power_bi/theme/DubaiPremium.json` uses the same family on dark translucent panels, with a slightly lighter blue (`#338ced`) for contrast.

## Photographs

All come from Wikimedia Commons under CC0, CC BY or CC BY-SA; non-commercial and no-derivatives licences are rejected by the script. They are resized and cropped, and each is credited where it appears or on a credits page. CC BY-SA pictures stay under CC BY-SA if you redistribute a modified copy. They illustrate places; they are not evidence for any figure.

No suitable verified photograph was found for Jumeirah Village Circle, Jumeirah Village Triangle, Dubai Studio City, Dubai Sports City, Down Town Jabal Ali and others. Those areas show "No verified photograph of this area" instead of a substitute.

To add one: put its Commons title in `selection.json` with the area keys it shows, then run `python shared/assets/build_images.py`.
