"use client";

import { PageTitle, Panel, Ready, Table } from "@/components/ui";
import { useData, type Insights, type Meta } from "@/lib/data";
import { monthName, num } from "@/lib/format";

const SOURCES = [
  { s: "Dubai Real Estate Data (dubairealestatedata.com)", u: "Registered sales, record level", l: "Dubai Open Data Licence" },
  { s: "Data Dubai (datadubai.ae), a brokerage-run republication", u: "Rent contracts; sales cross-check; community names", l: "CC BY 4.0 as stated by publisher" },
  { s: "OpenStreetMap contributors", u: "Community boundaries", l: "ODbL" },
  { s: "Dubai Land Department", u: "Original register behind the sales and rent data", l: "Official files could not be reached; see limitations" },
];

const RULES = [
  { k: "Scope", v: "Residential apartments and villas only. Villas may include townhouses. Commercial property, land, hotel units and labour camps are excluded." },
  { k: "Median price per sq ft", v: "Median of price divided by size. Villa size records changed basis in 2026, so villa growth uses price instead." },
  { k: "Gross rental yield", v: "Median annual rent ÷ median ready-home sale price × 100, matched by area, home type, bedrooms and (apartments) size band, at least 30 of each. Not net of any cost." },
  { k: "Year-on-year change", v: "Last 12 months against the 12 before, compared like for like by bedrooms (and ready or off-plan for prices), weighted by current volume." },
  { k: "Opportunity Score", v: "30% price growth, 25% yield, 20% rent growth, 15% activity, 10% stability, each as a percentile within its home type. Missing parts mean no score." },
  { k: "Minimum sample", v: "30 records for a median; 10 for a monthly point. Smaller samples are left blank." },
];

const LIMITS = [
  "Figures come from republished copies of the Land Department register, not from files downloaded from the official portal.",
  "Both sales sources copy the same register, so their agreement does not prove the values are correct.",
  "Rent records have no contract ID and are dated by lease start.",
  "Floor, view, condition and unit identity are not available. This is market-level analysis, not property valuation.",
  "A high yield does not make a good investment: costs, vacancy, liquidity, volatility and financing matter.",
  "Past relationships and forecasts do not prove cause and do not guarantee outcomes.",
];

export default function Methodology() {
  const meta = useData<Meta>("meta.json");
  const insights = useData<Insights>("insights.json");
  return (
    <>
      <PageTitle title="Methodology & Data Sources" question="Where the numbers come from, how they are calculated and what they cannot show." />
      <Ready loads={[meta, insights]}>
        {() => (
          <div className="space-y-5">
            <Panel title="Data" note={`Retrieved ${meta.data!.retrieved}. Figures run to ${monthName(meta.data!.asOf)}.`}>
              <p className="text-sm mb-3">{num(meta.data!.sales)} residential sales and {num(meta.data!.rents)} residential rent contracts across {num(meta.data!.areas)} areas.</p>
              <Table columns={[{ key: "s", label: "Source" }, { key: "u", label: "Used for" }, { key: "l", label: "Licence" }]} rows={SOURCES} />
            </Panel>
            <Panel title="Definitions and rules">
              <Table columns={[{ key: "k", label: "Item" }, { key: "v", label: "Rule" }]} rows={RULES} />
            </Panel>
            <Panel title="Statistical findings">
              <dl className="text-sm space-y-3">
                {insights.data!.findings.map((f) => (<div key={f.topic}><dt className="font-semibold">{f.topic}</dt><dd>{f.finding}</dd></div>))}
              </dl>
            </Panel>
            <Panel title="Limitations"><ul className="list-disc pl-5 text-sm space-y-1">{LIMITS.map((l) => <li key={l}>{l}</li>)}</ul></Panel>
            <Panel title="About"><p className="text-sm">Dubai Real Estate Market Intelligence was developed by Ebraam Saber, project owner. It is an independent analysis and is not endorsed by the Dubai Land Department or the Government of Dubai.</p></Panel>
          </div>
        )}
      </Ready>
    </>
  );
}
