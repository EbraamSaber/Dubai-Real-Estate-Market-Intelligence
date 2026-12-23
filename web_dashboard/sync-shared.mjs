// Copy the shared data, map shapes and photographs into public/ so the static site can serve them.
import { cp, mkdir, rm } from "node:fs/promises";
import { fileURLToPath } from "node:url";

const shared = fileURLToPath(new URL("../shared/", import.meta.url));
const site = fileURLToPath(new URL("./public/", import.meta.url));
for (const name of ["data", "images"]) await rm(site + name, { recursive: true, force: true });
await mkdir(site, { recursive: true });
await cp(shared + "data", site + "data", { recursive: true });
await cp(shared + "geography/areas.geojson", site + "data/areas.geojson");
await cp(shared + "assets/images.json", site + "data/images.json");
await cp(shared + "kpis.json", site + "data/kpis.json");
await cp(shared + "assets/images", site + "images", { recursive: true });
