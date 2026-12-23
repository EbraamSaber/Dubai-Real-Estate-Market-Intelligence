"use client";

import { useState } from "react";
import { EChart } from "../../../shared/components/EChart";
import { AXIS, SERIES, TOOLTIP } from "../../../shared/design/theme";
import { Hero, Panel, Ready, Select, Table } from "@/components/ui";
import { useData, type Area, type Forecasts, type Insights } from "@/lib/data";
import { monthName, num, pct } from "@/lib/format";

const METRICS: Record<string, { label: string; unit: string }> = {
  sale_psf: { label: "Sale price per sq ft", unit: "AED per sq ft" },
  rent_annual: { label: "Annual rent", unit: "AED per year" },
};

export default function Forecast() {
  const forecasts = useData<Forecasts>("forecasts.json");
  const insights = useData<Insights>("insights.json");
  const areas = useData<Area[]>("areas.json");
  const [metric, setMetric] = useState("rent_annual");
  const [name, setName] = useState("Dubai apartments");

  return (
    <>
      <Hero photo="palm" kicker="Outlook" title="Forecast & Risk" question="What can history support predicting, and where are the risks?" />
      <Ready loads={[forecasts, insights, areas]}>
        {() => {
          const f = forecasts.data!;
          const names = [...new Set(f.selection.filter((s) => s.metric === metric).map((s) => s.series))];
          const current = names.includes(name) ? name : names[0];
          const history = f.history.filter((h) => h.metric === metric && h.series === current);
          const future = f.output.filter((o) => o.metric === metric && o.series === current);
          const months = [...new Set([...history.map((h) => h.month), ...future.map((o) => o.target)])].sort();
          const value = new Map(history.map((h) => [h.month, h.value]));
          const next = new Map(future.map((o) => [o.target, o]));
          const checks = f.selection.filter((s) => s.metric === metric && s.series === current);
          const published = f.selection.filter((s) => s.reliable).length;
          return (
            <div className="space-y-5">
              <p className="lux-card text-sm">
                Only {published} of {f.selection.length} forecast tests passed: beating a “no change” guess on two separate past periods, with a typical
                miss of 10% or less. With this many tests, some passes may be luck. Apartments only.
              </p>
              <div className="flex flex-wrap gap-4">
                <Select label="Measure" value={metric} onChange={setMetric} options={Object.entries(METRICS).map(([v, m]) => ({ value: v, label: m.label }))} />
                <Select label="Area" value={current} onChange={setName} options={names.map((n) => ({ value: n, label: n }))} />
              </div>
              <Panel title={`${METRICS[metric].label}: ${current}`} note="Solid line: recorded. Points with bars: forecast and its 80% range from past errors.">
                <EChart height={340} label="Recorded values and forecasts" option={{
                  grid: { left: 8, right: 32, top: 64, bottom: 8, containLabel: true },
                  legend: { top: 0, left: 0 },
                  tooltip: { trigger: "axis", ...TOOLTIP, valueFormatter: (v) => (v == null || Array.isArray(v) ? "–" : num(v as number)) },
                  xAxis: { type: "category", data: months.map(monthName), ...AXIS },
                  yAxis: { type: "value", name: METRICS[metric].unit, scale: true, ...AXIS },
                  series: [
                    { type: "line", name: "Recorded", data: months.map((m) => value.get(m) ?? null), showSymbol: false, color: SERIES[0] },
                    { type: "scatter", name: "Forecast", symbol: "diamond", symbolSize: 12, color: SERIES[1], data: months.map((m) => next.get(m)?.forecast ?? null),
                      markLine: { symbol: "none", silent: true, label: { show: false }, lineStyle: { color: SERIES[1], width: 2, type: "solid" },
                        data: future.map((o) => [{ coord: [monthName(o.target), o.low_80] }, { coord: [monthName(o.target), o.high_80] }]) } },
                  ],
                }} />
                {!future.length && <p className="text-sm mt-2"><strong>No forecast is published for this series:</strong> it did not pass the tests below.</p>}
                {future.map((o) => (
                  <p key={o.horizon} className="text-sm mt-1">{o.horizon} months ({monthName(o.target)}): {num(o.forecast)} (range {num(o.low_80)} to {num(o.high_80)}), latest recorded {num(o.latest_actual)}.</p>
                ))}
              </Panel>
              <Panel title="How each forecast did on unseen months">
                <Table columns={[{ key: "h", label: "Horizon" }, { key: "m", label: "Model" }, { key: "e", label: "Model error (MAE)", numeric: true },
                  { key: "n", label: "No-change error", numeric: true }, { key: "p", label: "Typical miss", numeric: true }, { key: "v", label: "Result" }]}
                  rows={checks.map((c) => ({ h: `${c.horizon} months`, m: c.model.replace(/_/g, " "), e: num(c.test_mae), n: num(c.naive_test_mae), p: pct(c.test_mape),
                    v: c.reliable ? "Passed" : "Not reliable" }))} />
              </Panel>
              <div className="grid gap-5 lg:grid-cols-2">
                <Panel title="Most volatile areas" note="Spread of month-on-month price changes over 36 months">
                  <Table columns={[{ key: "l", label: "Area" }, { key: "h", label: "Type" }, { key: "v", label: "Volatility", numeric: true }]}
                    rows={[...areas.data!].filter((a) => a.volatility_pct != null).sort((a, b) => b.volatility_pct! - a.volatility_pct!).slice(0, 12)
                      .map((a) => ({ l: a.label, h: a.home_type, v: pct(a.volatility_pct) }))} />
                </Panel>
                <Panel title="Unusual months" note="Far outside the area's own previous 12 months. A prompt to investigate, nothing more.">
                  <Table columns={[{ key: "l", label: "Area" }, { key: "m", label: "Month" }, { key: "w", label: "Measure" }, { key: "g", label: "Gap", numeric: true }]}
                    rows={insights.data!.anomalies.map((a) => ({ l: `${a.label} · ${a.home_type}`, m: monthName(a.month), w: a.measure, g: pct(a.gap_from_usual_pct, 0, true) }))} />
                </Panel>
              </div>
            </div>
          );
        }}
      </Ready>
    </>
  );
}
