"use client";

import { useEffect, useState } from "react";
import type { FeatureCollection } from "geojson";
import { DubaiMap, MAP_METRICS, type MapMetric } from "../../../shared/components/DubaiMap";
import { HOME_OPTIONS, Hero, Panel, Ready, Segmented, Select, Table } from "@/components/ui";
import { useData, type Area, type HomeType, type Meta, type Photo, type Unmapped } from "@/lib/data";
import { aed, monthName, num, pct } from "@/lib/format";

export default function Explorer() {
  const areas = useData<Area[]>("areas.json");
  const shapes = useData<FeatureCollection>("areas.geojson");
  const unmapped = useData<Unmapped[]>("unmapped.json");
  const photos = useData<Photo[]>("images.json");
  const meta = useData<Meta>("meta.json");
  const [home, setHome] = useState<HomeType>("Apartment");
  const [metric, setMetric] = useState<MapMetric>("median_psf");
  const [filter, setFilter] = useState("");
  const [selected, setSelected] = useState<string | null>(null);

  useEffect(() => { setSelected(new URLSearchParams(location.search).get("area")); }, []);

  return (
    <>
      <Hero photo="marina" kicker="Geography" title="Map Explorer" question="Where does each area sit on price, rent, yield, activity, growth and score?" />
      <Ready loads={[areas, shapes, unmapped, photos, meta]}>
        {() => {
          const rows = areas.data!.filter((a) => a.home_type === home && a[metric] != null).sort((a, b) => (b[metric] as number) - (a[metric] as number));
          const shown = rows.filter((a) => a.label.toLowerCase().includes(filter.trim().toLowerCase()));
          const counts = meta.data!.map;
          return (
            <div className="space-y-5">
              <div className="flex flex-wrap gap-5 items-end">
                <Segmented label="Home type" value={home} onChange={setHome} options={HOME_OPTIONS} />
                <Select label="Measure" value={metric} onChange={(v) => setMetric(v as MapMetric)} options={Object.entries(MAP_METRICS).map(([value, m]) => ({ value, label: m.label }))} />
              </div>
              <DubaiMap shapes={shapes.data!} areas={areas.data!} unmapped={unmapped.data!} home={home} metric={metric} height={600} cooperative
                photos={photos.data!} photoSrc={(p) => `/images/${p.file}`} selected={selected} onSelect={setSelected} />
              <p className="lux-note">
                12 months to {monthName(meta.data!.asOf)}. {counts.boundary} areas use an OpenStreetMap boundary, {counts.outline} a community outline
                (dashed; not the official boundary), {counts.point} a location point, and {counts.unmapped} are not mapped. Shapes cover {pct(counts.shapeSalesShare * 100)} of sales.
              </p>
              <Panel title="Ranked areas" note={`Select a row to show it on the map. Medians need at least ${meta.data!.minSample} records.`}
                actions={<input className="control" aria-label="Filter the table" placeholder="Filter areas" value={filter} onChange={(e) => setFilter(e.target.value)} />}>
                <Table onRow={(i) => { setSelected(shown[i].area_key); scrollTo({ top: 200 }); }}
                  columns={[{ key: "label", label: "Area" }, { key: "sales", label: "Sales", numeric: true }, { key: "price", label: "Median price", numeric: true },
                    { key: "psf", label: "AED / sq ft", numeric: true }, { key: "rent", label: "Median rent", numeric: true },
                    { key: "yield", label: "Gross yield", numeric: true }, { key: "growth", label: "Price change", numeric: true }, { key: "score", label: "Score", numeric: true }]}
                  rows={shown.map((a) => ({ label: a.label, sales: num(a.sales), price: aed(a.median_price), psf: num(a.median_psf),
                    rent: aed(a.median_rent), yield: pct(a.gross_yield_pct, 2), growth: pct(a.price_growth_pct, 1, true), score: num(a.score, 1) }))} />
              </Panel>
              <Panel title="Areas not on the map" note="No boundary, outline or location point with a matching name in the OpenStreetMap extract">
                <Table columns={[{ key: "label", label: "Area" }, { key: "sales", label: "Sales, 12 months", numeric: true }]}
                  rows={unmapped.data!.map((u) => ({ label: u.label, sales: num(u.sales) }))} />
              </Panel>
            </div>
          );
        }}
      </Ready>
    </>
  );
}
