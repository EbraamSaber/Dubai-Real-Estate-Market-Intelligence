// MapLibre 6 runs a separate worker module; bundlers cannot locate it, so it is served from /maplibre.
import { copyFile, mkdir } from "node:fs/promises";

await mkdir(new URL("./public/maplibre/", import.meta.url), { recursive: true });
for (const file of ["maplibre-gl-worker.mjs", "maplibre-gl-shared.mjs"]) {
  await copyFile(new URL(`./node_modules/maplibre-gl/dist/${file}`, import.meta.url),
                 new URL(`./public/maplibre/${file}`, import.meta.url));
}
