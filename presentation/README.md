# Presentation

A 20-slide deck in one HTML file: `dist/Dubai_Real_Estate_Market_Intelligence.html`.

## Show it

Open the file in a browser (double-click). No server is needed.

| Action | Keys |
|---|---|
| Next / previous | → ↓ Page Down Space / ← ↑ Page Up, or swipe |
| First / last | Home / End |
| Full screen | F |
| Slide list | the "n / 20" button |
| One slide directly | add `#9` to the address |

Everything is inside the file (data, charts, photographs) except the **map background**, which is loaded from [OpenFreeMap](https://openfreemap.org). Without a connection the area shapes still draw on a plain background. While the pointer is over the map, arrow keys move the map, so use the on-screen arrows to leave that slide.

Animations are switched off when the operating system asks for reduced motion. Printing to PDF from the browser gives one slide per page.

## Change it

```bash
npm ci                 # from the repository root
npm run deck:dev       # live preview
npm run deck:build     # rewrite dist/
```

Slides are in `src/slides.tsx`. Figures come from `shared/data`, so run the pipeline first if the data changed. The two dashboard pictures on the "One design" slide are copies taken by `python shared/assets/build_images.py --screens` from `visuals/dashboard/`.
