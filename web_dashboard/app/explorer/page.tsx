"use client";

import { useMemo, useState } from "react";
import type { FeatureCollection } from "geojson";
import AreaMap from "@/components/AreaMap";
import { HOME_OPTIONS, PageTitle, Panel, Ready, Select, Table } from "@/components/ui";
import { useData, type Area, type HomeType, type Meta } from "@/lib/data";
import { aed, monthName, num, pct } from "@/lib/format";

const METRICS: Record<string, { label: string; unit: string; digits: number }> = {
  median_psf: { label: "Median price per sq ft", unit: "AED per sq ft", digits: 0 },
  median_price: { label: "Median sale price", unit: "AED", digits: 0 },
  median_rent: { label: "Median annual rent", unit: "AED per year", digits: 0 },
  gross_yield_pct: { label: "Gross rental yield", unit: "% gross yield", digits: 2 },
  sales: { label: "Sales (transaction activity)", unit: "sales", digits: 0 },
  price_growth_pct: { label: "Price change, year on year", unit: "% change", digits: 1 },
};

export default function Explorer() {
  const areas = useData<Area[]>("areas.json");
  const shapes = useData<FeatureCollection>("areas.geojson");
  const meta = useData<Meta>("meta.json");
  const [home, setHome] = useState<HomeType>("Apartment");
  const [metric, setMetric] = useState("median_psf");
  const [search, setSearch] = useState("");

  const rows = useMemo(() => (areas.data ?? [])
    .filter((a) => a.home_type === home && a[metric as keyof Area] != null)
    .sort((a, b) => (b[metric as keyof Area] as number) - (a[metric as keyof Area] as number)), [areas.data, home, metric]);
  const values = useMemo(() => new Map(rows.map((a) => [a.area_key, a[metric as keyof Area] as number])), [rows, metric]);
  const shown = rows.filter((a) => a.label.toLowerCase().includes(search.trim().toLowerCase()));

  return (
    <>
      <PageTitle title="Market Explorer" question="Where does each area sit on price, rent, yield, activity and growth?" />
      <Ready loads={[areas, shapes, meta]}>
        {() => (
          <div className="space-y-5">
            <div className="flex flex-wrap gap-4 items-end">
              <Select label="Home type" value={home} onChange={(v) => setHome(v as HomeType)} options={HOME_OPTIONS} />
              <Select label="Measure" value={metric} onChange={setMetric}
                options={Object.entries(METRICS).map(([value, m]) => ({ value, label: m.label }))} />
              <label className="text-xs text-muted flex flex-col gap-1">Search community or area
                <input className="control text-ink" value={search} onChange={(e) => setSearch(e.target.value)} placeholder="e.g. Marina" />
              </label>
            </div>
            <Panel title={`${METRICS[metric].label} by area`} note={`12 months to ${monthName(meta.data!.asOf)}. Areas without a matching OpenStreetMap boundary appear only in the table.`}>
              <AreaMap shapes={shapes.data!} values={values} title={METRICS[metric].unit} digits={METRICS[metric].digits} />
            </Panel>
            <Panel title="Ranked areas" note={`Medians need at least ${meta.data!.minSample} records. Villa price per sq ft is not comparable across years.`}>
              <Table
                columns={[{ key: "label", label: "Area" }, { key: "sales", label: "Sales", numeric: true }, { key: "price", label: "Median price", numeric: true },
                  { key: "psf", label: "AED / sq ft", numeric: true }, { key: "rent", label: "Median rent", numeric: true },
                  { key: "yield", label: "Gross yield", numeric: true }, { key: "growth", label: "Price change", numeric: true }]}
                rows={shown.map((a) => ({ label: a.label, sales: num(a.sales), price: aed(a.median_price), psf: num(a.median_psf),
                  rent: aed(a.median_rent), yield: pct(a.gross_yield_pct, 2), growth: pct(a.price_growth_pct, 1, true) }))}
              />
            </Panel>
          </div>
        )}
      </Ready>
    </>
  );
}
