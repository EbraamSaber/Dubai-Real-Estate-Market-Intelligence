"use client";

import { useState } from "react";
import { EChart } from "../../../shared/components/EChart";
import { scatterOption } from "../../../shared/design/theme";
import { Empty, HOME_OPTIONS, Hero, Panel, Ready, Segmented, Table } from "@/components/ui";
import { useData, type Area, type HomeType, type Insights } from "@/lib/data";
import { num, pct, shortName } from "@/lib/format";

const PARTS = [
  ["part_price_growth", "Price growth", 30], ["part_yield", "Gross yield", 25], ["part_rent_growth", "Rent growth", 20],
  ["part_activity", "Activity", 15], ["part_stability", "Stability", 10],
] as const;
const BASELINE = PARTS.map((p) => p[2] as number);

export default function Investment() {
  const areas = useData<Area[]>("areas.json");
  const insights = useData<Insights>("insights.json");
  const [home, setHome] = useState<HomeType>("Apartment");
  const [weights, setWeights] = useState<number[]>(BASELINE);
  const changed = weights.some((w, i) => w !== BASELINE[i]);

  return (
    <>
      <Hero photo="creek" kicker="Opportunity Score" title="Investment Opportunities" question="Which areas combine growth, yield, activity and stability, and how firm is that ranking?" />
      <Ready loads={[areas, insights]}>
        {() => {
          const all = areas.data!.filter((a) => a.home_type === home);
          const total = weights.reduce((a, b) => a + b, 0);
          const scored = all.filter((a) => a.score != null).map((a) => ({
            ...a, yours: total ? PARTS.reduce((sum, [key], i) => sum + (a[key] as number) * weights[i], 0) / total : 0,
          })).sort((a, b) => b.yours - a.yours);
          const clusters = [...new Set(scored.map((a) => a.cluster_name).filter(Boolean))] as string[];
          const groups = clusters.length ? clusters : ["Areas"];
          return (
            <div className="space-y-5">
              <p className="lux-card text-sm">
                The score compares areas of one home type. It is a shortlist aid, not a promise of returns. Weights are assumptions.
                {home === "Villa" && <strong> Villa rankings are unstable: rank correlation with a window six months earlier is only {num(insights.data!.timeStability.Villa, 2)}.</strong>}
              </p>
              <Segmented label="Home type" value={home} onChange={setHome} options={HOME_OPTIONS} />
              <Panel title="Try your own weights" note="Moves the ranking below. The published baseline is 30 / 25 / 20 / 15 / 10.">
                <div className="grid gap-4 sm:grid-cols-5">
                  {PARTS.map(([, label], i) => (
                    <label key={label} className="text-xs text-muted">{label}: <strong>{total ? num((weights[i] / total) * 100) : 0}%</strong>
                      <input type="range" min={0} max={60} value={weights[i]} className="w-full"
                        onChange={(e) => setWeights(weights.map((w, j) => (j === i ? Number(e.target.value) : w)))} />
                    </label>
                  ))}
                </div>
                {changed && <button className="btn mt-3" onClick={() => setWeights(BASELINE)}>Return to baseline</button>}
              </Panel>
              <Panel title={changed ? "Ranking with your weights" : "Opportunity Score ranking"}
                note={`Parts are percentile positions from 0 to 100 within ${home.toLowerCase()} areas. ${num(all.length - scored.length)} areas lack at least one part and are not ranked.`}>
                <Table
                  columns={[{ key: "n", label: "#", numeric: true }, { key: "label", label: "Area" }, { key: "s", label: "Score", numeric: true },
                    { key: "r", label: "Likely rank range" }, { key: "old", label: "Rank 6 months earlier", numeric: true },
                    ...PARTS.map(([key, label]) => ({ key, label, numeric: true }))]}
                  rows={scored.map((a, i) => ({
                    n: i + 1, label: a.label, s: num(a.yours, 1), r: `${num(a.rank_p05)} to ${num(a.rank_p95)}`, old: num(a.rank_6m_earlier),
                    ...Object.fromEntries(PARTS.map(([key]) => [key, num(a[key] as number)])),
                  }))}
                />
              </Panel>
              <Panel title="Gross yield against price growth"
                note={home === "Apartment" ? `Colours are cluster profiles. Grouping is weak (silhouette ${num(insights.data!.clusterSilhouette, 2)}), so treat it as a rough guide.` : "Villa areas are too few to cluster."}>
                {scored.length ? (
                  <EChart height={400} label="Scatter of gross yield against price growth"
                    option={scatterOption(scored.map((x) => ({ x: x.price_growth_pct!, y: x.gross_yield_pct!, name: shortName(x.label), group: home === "Apartment" ? x.cluster_name ?? "Areas" : "Villa areas" })),
                      home === "Apartment" ? groups : ["Villa areas"], "Price change, year on year (%)", "Gross yield (%)", home === "Apartment")} />
                ) : <Empty />}
              </Panel>
              <Panel title="How much the assumptions matter" note="Rank correlation with the baseline (1 means unchanged)">
                <Table columns={[{ key: "s", label: "Change tested" }, { key: "c", label: "Rank correlation", numeric: true }, { key: "m", label: "Largest rank move", numeric: true }]}
                  rows={insights.data!.sensitivity.map((s) => ({ s: s.scenario.replace(/_/g, " "), c: num(s.spearman, 3), m: num(s.max_rank_move) }))} />
              </Panel>
            </div>
          );
        }}
      </Ready>
    </>
  );
}
