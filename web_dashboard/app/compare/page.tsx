"use client";

import { useState } from "react";
import { Chart, SERIES, lineOption } from "@/components/Chart";
import { HOME_OPTIONS, PageTitle, Panel, Ready, Select, Table } from "@/components/ui";
import { useData, type Area, type HomeType, type SeriesPoint } from "@/lib/data";
import { aed, monthName, num, pct } from "@/lib/format";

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

  return (
    <>
      <PageTitle title="Community Comparison" question="How do up to three areas differ on the same measures?" />
      <Ready loads={[areas, series]}>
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
                <Select label="Home type" value={home} onChange={(v) => { setHome(v as HomeType); setPicked([]); }} options={HOME_OPTIONS} />
                {[0, 1, 2].map((i) => (
                  <Select key={i} label={`Area ${i + 1}`} value={keys[i] ?? "none"}
                    onChange={(v) => setPicked(keys.map((k, j) => (j === i ? v : k ?? "none")))}
                    options={[{ value: "none", label: "None" }, ...list.map((a) => ({ value: a.area_key, label: a.label }))]} />
                ))}
              </div>
              <Panel title="Side by side" note="Last 12 months">
                <Table columns={[{ key: "m", label: "Measure" }, ...chosen.map((a, i) => ({ key: `a${i}`, label: a.label, numeric: true }))]}
                  rows={chosen.length ? MEASURES.map(([label, get]) => ({ m: label, ...Object.fromEntries(chosen.map((a, i) => [`a${i}`, get(a)])) })) : []} />
              </Panel>
              <Panel title={home === "Apartment" ? "Median price per sq ft" : "Median sale price"} note="Since 2019; blank where there are fewer than 10 sales">
                <Chart height={340} label="Price trend of the chosen areas" option={lineOption(months.map(monthName), lines(home === "Apartment" ? "psf" : "price"), home === "Apartment" ? "AED per sq ft" : "AED")} />
              </Panel>
              <Panel title="Median annual rent" note="Since 2019; blank where there are fewer than 10 contracts">
                <Chart height={340} label="Rent trend of the chosen areas" option={lineOption(months.map(monthName), lines("rent"), "AED per year")} />
              </Panel>
            </div>
          );
        }}
      </Ready>
    </>
  );
}
