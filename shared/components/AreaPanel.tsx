"use client";

import { aed, num, pct, shortName } from "../lib/format";
import type { Area, HomeType, MapKind, Photo, Unmapped } from "../lib/types";

export const KIND_LABEL: Record<MapKind, string> = {
  boundary: "Boundary from OpenStreetMap",
  outline: "Community outline, not an official boundary",
  point: "Location point only, not a boundary",
};

export function AreaPanel({ areaKey, home, areas, unmapped, photo, photoSrc }: {
  areaKey: string | null; home: HomeType; areas: Area[]; unmapped: Unmapped[];
  photo?: Photo; photoSrc?: string;
}) {
  if (!areaKey) {
    return (
      <aside className="area-panel" aria-live="polite">
        <div className="area-body">
          <div className="lux-kicker">Area details</div>
          <p className="lux-note">Select an area on the map, or search by name, to see its figures for the last 12 months.</p>
        </div>
      </aside>
    );
  }
  const rows = areas.filter((a) => a.area_key === areaKey);
  const area = rows.find((a) => a.home_type === home);
  const any = area ?? rows[0];
  const label = any?.label ?? unmapped.find((u) => u.area_key === areaKey)?.label ?? areaKey;
  const kind = any?.map_kind ?? null;
  const ranked = areas.filter((a) => a.home_type === home && a.rank != null).length;
  const community = shortName(label);
  const dld = label.includes(" (") ? label.slice(label.indexOf(" (") + 2, -1) : null;

  const metrics: [string, string | null][] = area ? [
    ["Median sale price", area.median_price == null ? null : aed(area.median_price)],
    ["Price per sq ft", area.median_psf == null ? null : `AED ${num(area.median_psf)}`],
    ["Median annual rent", area.median_rent == null ? null : aed(area.median_rent)],
    ["Gross rental yield", area.gross_yield_pct == null ? null : pct(area.gross_yield_pct, 2)],
    ["Price change", area.price_growth_pct == null ? null : pct(area.price_growth_pct, 1, true)],
    ["Rent change", area.rent_growth_pct == null ? null : pct(area.rent_growth_pct, 1, true)],
    ["Opportunity Score", area.score == null ? "Insufficient data" : num(area.score, 1)],
    ["Score rank", area.rank == null ? null : `${num(area.rank)} of ${ranked}`],
    ["Sales, 12 months", num(area.sales)],
    ["Rent contracts", num(area.contracts)],
  ] : [];

  return (
    <aside className="area-panel" aria-live="polite">
      <figure className="area-photo">
        {photo && photoSrc ? (
          <>
            <img src={photoSrc} alt={photo.subject} loading="lazy" />
            <figcaption>{photo.artist} · {photo.licence}</figcaption>
          </>
        ) : <figcaption>No verified photograph of this area</figcaption>}
      </figure>
      <div className="area-body">
        <div className="area-name">{community}</div>
        {dld && <div className="lux-note">DLD area: {dld}</div>}
        <span className={`chip ${kind === "boundary" ? "gold" : ""}`}>{kind ? KIND_LABEL[kind] : "Not shown on the map"}</span>
        {!kind && <p className="lux-note">No boundary, outline or location point with a matching name in the OpenStreetMap extract.</p>}
        {area ? (
          <dl className="area-metrics">
            {metrics.filter(([, v]) => v !== null).map(([k, v]) => (<div key={k}><dt>{k}</dt><dd>{v}</dd></div>))}
          </dl>
        ) : (
          <p className="lux-note">Fewer than 30 sales and rent contracts for {home.toLowerCase()}s here in the last 12 months.</p>
        )}
        {area && <p className="lux-note">{home}s, 12 months. Figures needing more records than the area has are left out. Yield is before all costs.</p>}
      </div>
    </aside>
  );
}
