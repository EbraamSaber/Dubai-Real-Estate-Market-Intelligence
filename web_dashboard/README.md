# Web dashboard

A static Next.js site: overview, map explorer, sales, rentals, opportunities, comparison, forecast and methodology pages.

## Run

From the repository root:

```bash
npm ci
npm run web:dev                      # development server
npm run web:build && npm run web:serve   # production build at http://127.0.0.1:3000
```

The build writes `web_dashboard/out/`, which any static file host can serve. Set `PORT` to change the port.

## Where things come from

- Figures: `shared/data` (written by `src/analytics/export.py`). `sync-shared.mjs` copies them, the map shapes and the photographs into `public/` before each run. Do not edit the copies.
- Colours, type and components: `shared/design` and `shared/components`.
- Map: MapLibre with the OpenFreeMap "positron" style (free, no key, attribution required) and area shapes from OpenStreetMap. The public OpenFreeMap service has no uptime guarantee; for a busy public site, host the tiles yourself or use a paid provider by changing the style address in `shared/components/DubaiMap.tsx`.

## Map honesty

Solid shapes are OpenStreetMap boundaries. Dashed shapes are residential outlines, not official boundaries. Rings are location points only. Areas with no matching name are listed under the map instead of being placed by guess.
