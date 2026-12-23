"use client";

import { Hero, Panel, Ready, Table } from "@/components/ui";
import { useData, type Insights, type Meta, type Photo } from "@/lib/data";
import { monthName, num, pct } from "@/lib/format";

const SOURCES = [
  { s: "Dubai Real Estate Data (dubairealestatedata.com)", u: "Registered sales, record level", l: "Dubai Open Data Licence" },
  { s: "Data Dubai (datadubai.ae), a brokerage-run republication", u: "Rent contracts; sales cross-check; community names", l: "CC BY 4.0 as stated by publisher" },
  { s: "OpenStreetMap contributors", u: "Area boundaries, community outlines, location points", l: "ODbL" },
  { s: "OpenFreeMap / OpenMapTiles", u: "Basemap tiles in the browser", l: "Attribution required; data ODbL" },
  { s: "Dubai Land Department", u: "Original register behind the sales and rent data", l: "Official files could not be reached; see limitations" },
];

const LIMITS = [
  "Figures come from republished copies of the Land Department register, not from files downloaded from the official portal.",
  "Both sales sources copy the same register, so their agreement does not prove the values are correct.",
  "Rent records have no contract ID and are dated by lease start.",
  "Floor, view, condition and unit identity are not available. This is market-level analysis, not property valuation.",
  "A high yield does not make a good investment: costs, vacancy, liquidity, volatility and financing matter.",
  "Community outlines on the map are OpenStreetMap residential footprints, not the official area boundaries.",
  "Past relationships and forecasts do not prove cause and do not guarantee outcomes.",
];

export default function Methodology() {
  const meta = useData<Meta>("meta.json");
  const insights = useData<Insights>("insights.json");
  const kpis = useData<{ key: string; label: string; unit: string; definition: string }[]>("kpis.json");
  const photos = useData<Photo[]>("images.json");
  return (
    <>
      <Hero photo="skyline" kicker="Transparency" title="Methodology & Data Sources" question="Where the numbers come from, how they are calculated and what they cannot show." />
      <Ready loads={[meta, insights, kpis, photos]}>
        {() => (
          <div className="space-y-5">
            <Panel title="Data" note={`Retrieved ${meta.data!.retrieved}. Figures run to ${monthName(meta.data!.asOf)}.`}>
              <p className="text-sm mb-3">{num(meta.data!.sales)} residential sales and {num(meta.data!.rents)} residential rent contracts across {num(meta.data!.areas)} areas. Residential apartments and villas only; villas may include townhouses.</p>
              <Table columns={[{ key: "s", label: "Source" }, { key: "u", label: "Used for" }, { key: "l", label: "Licence" }]} rows={SOURCES} />
            </Panel>
            <Panel title="Definitions" note="The same definitions are used in the presentation and Power BI">
              <Table columns={[{ key: "label", label: "Measure" }, { key: "unit", label: "Unit" }, { key: "definition", label: "Rule" }]} rows={kpis.data!.map((k) => ({ ...k }))} />
            </Panel>
            <Panel title="Map coverage">
              <p className="text-sm">{meta.data!.map.boundary} boundaries, {meta.data!.map.outline} community outlines, {meta.data!.map.point} location points, {meta.data!.map.unmapped} areas not mapped. Boundaries and outlines cover {pct(meta.data!.map.shapeSalesShare * 100)} of the last 12 months&apos; sales.</p>
            </Panel>
            <Panel title="Statistical findings">
              <dl className="text-sm space-y-3">{insights.data!.findings.map((f) => (<div key={f.topic}><dt className="font-semibold">{f.topic}</dt><dd>{f.finding}</dd></div>))}</dl>
            </Panel>
            <Panel title="Limitations"><ul className="list-disc pl-5 text-sm space-y-1">{LIMITS.map((l) => <li key={l}>{l}</li>)}</ul></Panel>
            <Panel title="Photograph credits" note="Wikimedia Commons; resized for the web">
              <Table columns={[{ key: "s", label: "Subject" }, { key: "a", label: "Author" }, { key: "l", label: "Licence" }, { key: "v", label: "Location check" }]}
                rows={photos.data!.map((p) => ({ s: <a className="underline" href={p.source} target="_blank" rel="noreferrer">{p.subject}</a>, a: p.artist, l: p.licence, v: p.verification }))} />
            </Panel>
            <Panel title="About"><p className="text-sm">Dubai Real Estate Market Intelligence was developed by Ebraam Saber, project owner. It is an independent analysis and is not endorsed by the Dubai Land Department or the Government of Dubai.</p></Panel>
          </div>
        )}
      </Ready>
    </>
  );
}
