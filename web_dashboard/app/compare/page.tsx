"use client";

import { useState } from "react";
import { EChart } from "../../../shared/components/EChart";
import { SERIES, lineOption } from "../../../shared/design/theme";
import { HOME_OPTIONS, Hero, Panel, Ready, Segmented, Select, Table } from "@/components/ui";
import { useData, type Area, type HomeType, type Photo, type SeriesPoint } from "@/lib/data";
import { aed, monthName, num, pct, shortName } from "@/lib/format";

const MEASURES: [string, (a: Area) => string][] = [
  ["Sales, last 12 months", (a) => num(a.sales)], ["Median sale price", (a) => aed(a.median_price)],
  ["Median price per sq ft", (a) => num(a.median_psf)], ["Off-plan share", (a) => pct(a.offplan_share == null ? null : a.offplan_share * 100)],
  ["Rent contracts", (a) => num(a.contracts)], ["Median annual rent", (a) => aed(a.median_rent)],
  ["Gross rental yield", (a) => pct(a.gross_yield_pct, 2)], ["Price change", (a) => pct(a.price_growth_pct, 1, true)],
  ["Rent change", (a) => pct(a.rent_growth_pct, 1, true)], ["Monthly price volatility", (a) => pct(a.volatility_pct)],
  ["Opportunity Score", (a) => (a.score == null ? "Insufficient data" : num(a.score, 1))],
];

export default function Compare() {
  const areas = useData<Area[]>("areas.json");
  const series = useData<SeriesPoint[]>("series.json");
  const [home, setHome] = useState<HomeType>("Apartment");
  const [picked, setPicked] = useState<string[]>([]);
  const photos = useData<Photo[]>("images.json");

  return (
    <>
      <Hero photo="downtown" kicker="Side by side" title="Community Comparison" question="How do up to three areas differ on the same measures?" />
      <Ready loads={[areas, series, photos]}>
        {() => {
          const list = areas.data!.filter((a) => a.home_type === home);
          const keys = [0, 1, 2].map((i) => (list.some((a) => a.area_key === picked[i]) || picked[i] === "none" ? picked[i] : list[i]?.area_key));
          const chosen = keys.map((k) => list.find((a) => a.area_key === k)).filter(Boolean) as Area[];
          const own = chosen.map((a) => series.data!.filter((s) => s.area_key === a.area_key && s.home_type === home));
          const months = [...new Set(own.flat().map((s) => s.month))].sort();
          const lines = (key: "psf" | "rent" | "price") => chosen.map((a, i) => {
            const byMonth = new Map(own[i].map((s) => [s.month, s[key]]));
            return { name: a.label, color: SERIES[i], data: months.map((m) => byMonth.get(m) ?? null) };
          });
          return (
            <div className="space-y-5">
              <div className="flex flex-wrap gap-4">
                <Segmented label="Home type" value={home} onChange={(v: HomeType) => { setHome(v); setPicked([]); }} options={HOME_OPTIONS} />
                {[0, 1, 2].map((i) => (
                  <Select key={i} label={`Area ${i + 1}`} value={keys[i] ?? "none"}
                    onChange={(v) => setPicked(keys.map((k, j) => (j === i ? v : k ?? "none")))}
                    options={[{ value: "none", label: "None" }, ...list.map((a) => ({ value: a.area_key, label: a.label }))]} />
                ))}
              </div>
              <div className="grid gap-4 sm:grid-cols-3">
                {chosen.map((a, i) => {
                  const p = photos.data!.find((x) => x.areaKeys.includes(a.area_key));
                  return (
                    <figure key={a.area_key} className="lux-card overflow-hidden" style={{ padding: 0, borderTop: `3px solid ${SERIES[i]}` }}>
                      <div className="h-36 bg-navy">{p && <img src={`/images/${p.file}`} alt={p.subject} className="h-full w-full object-cover" />}</div>
                      <figcaption className="p-3">
                        <div className="lux-title">{shortName(a.label)}</div>
                        <div className="lux-note">{p ? `Photo: ${p.artist}, ${p.licence}` : "No verified photograph of this area"}</div>
                      </figcaption>
                    </figure>
                  );
                })}
              </div>
              <Panel title="Side by side" note="Last 12 months">
                <Table columns={[{ key: "m", label: "Measure" }, ...chosen.map((a, i) => ({ key: `a${i}`, label: a.label, numeric: true }))]}
                  rows={chosen.length ? MEASURES.map(([label, get]) => ({ m: label, ...Object.fromEntries(chosen.map((a, i) => [`a${i}`, get(a)])) })) : []} />
              </Panel>
              <Panel title={home === "Apartment" ? "Median price per sq ft" : "Median sale price"} note="Since 2019; blank where there are fewer than 10 sales">
                <EChart height={340} label="Price trend of the chosen areas" option={lineOption(months.map(monthName), lines(home === "Apartment" ? "psf" : "price"), home === "Apartment" ? "AED per sq ft" : "AED")} />
              </Panel>
              <Panel title="Median annual rent" note="Since 2019; blank where there are fewer than 10 contracts">
                <EChart height={340} label="Rent trend of the chosen areas" option={lineOption(months.map(monthName), lines("rent"), "AED per year")} />
              </Panel>
            </div>
          );
        }}
      </Ready>
    </>
  );
}
