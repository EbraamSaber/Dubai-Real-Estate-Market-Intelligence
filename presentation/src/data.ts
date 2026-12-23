/** Every figure in the deck comes from shared/data, written by the pipeline. */
import type { FeatureCollection } from "geojson";
import type { Area, Forecasts, Headline, Insights, Market, Meta, Photo, Unmapped } from "../../shared/lib/types";
import areasJson from "../../shared/data/areas.json";
import forecastsJson from "../../shared/data/forecasts.json";
import headlineJson from "../../shared/data/headline.json";
import insightsJson from "../../shared/data/insights.json";
import marketJson from "../../shared/data/market.json";
import metaJson from "../../shared/data/meta.json";
import unmappedJson from "../../shared/data/unmapped.json";
import shapesText from "../../shared/geography/areas.geojson?raw";
import photosJson from "../../shared/assets/images.json";

export const areas = areasJson as unknown as Area[];
export const forecasts = forecastsJson as unknown as Forecasts;
export const headline = headlineJson as unknown as Headline;
export const insights = insightsJson as unknown as Insights;
export const market = marketJson as unknown as Market;
export const meta = metaJson as unknown as Meta;
export const unmapped = unmappedJson as unknown as Unmapped[];
export const shapes = JSON.parse(shapesText) as FeatureCollection;
export const photos = photosJson as unknown as Photo[];

const files = import.meta.glob("../../shared/assets/images/*.jpg", { eager: true, query: "?inline", import: "default" }) as Record<string, string>;
const screens = import.meta.glob("../../shared/assets/screens/*.jpg", { eager: true, query: "?inline", import: "default" }) as Record<string, string>;
const find = (set: Record<string, string>, name: string) => Object.entries(set).find(([path]) => path.endsWith(`/${name}`))?.[1];

export const photoSrc = (photo: Photo) => find(files, photo.file) ?? "";
export const photo = (id: string) => photos.find((p) => p.id === id);
export const screen = (name: string) => find(screens, name) ?? "";

/** Pull a quoted figure out of the generated statistical findings; fail loudly if the wording changes. */
export function finding(pattern: RegExp): string {
  for (const f of insights.findings) {
    const match = `${f.topic} ${f.finding}`.match(pattern);
    if (match) return match[1];
  }
  throw new Error(`finding not found: ${pattern}`);
}
