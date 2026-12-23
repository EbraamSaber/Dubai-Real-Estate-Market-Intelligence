"use client";

import { useState } from "react";
import { EChart } from "../../../shared/components/EChart";
import { HOME_COLOR, SERIES, barOption, lineOption } from "../../../shared/design/theme";
import { HOME_OPTIONS, Hero, PERIOD_OPTIONS, Panel, Ready, Segmented, Table, since } from "@/components/ui";
import { useData, type Area, type Bedrooms, type HomeType, type Market, type Meta } from "@/lib/data";
import { aed, monthName, num, pct, shortName } from "@/lib/format";

export default function Rentals() {
  const areas = useData<Area[]>("areas.json");
  const market = useData<Market>("market.json");
  const bedrooms = useData<Bedrooms>("bedrooms.json");
  const [home, setHome] = useState<HomeType>("Apartment");
  const meta = useData<Meta>("meta.json");
  const [period, setPeriod] = useState("all");

  return (
    <>
      <Hero photo="jlt" kicker="Rentals" title="Rental Intelligence" question="What do homes rent for, how are rents moving, and what gross yield do they imply?" />
      <Ready loads={[areas, market, bedrooms, meta]}>
        {() => {
          const start = since(period, meta.data!.asOf);
          const trend = market.data!.rents.filter((r) => r.home_type === home && r.month >= start && r.month <= meta.data!.asOf);
          const months = trend.map((r) => monthName(r.month));
          const list = areas.data!.filter((a) => a.home_type === home);
          const top = (key: "median_rent" | "gross_yield_pct") => [...list].filter((a) => a[key] != null).sort((a, b) => b[key]! - a[key]!).slice(0, 10);
          const rent = top("median_rent"), yields = top("gross_yield_pct");
          return (
            <div className="space-y-5">
              <div className="flex flex-wrap gap-5">
                <Segmented label="Home type" value={home} onChange={setHome} options={HOME_OPTIONS} />
                <Segmented label="Time period" value={period} onChange={setPeriod} options={PERIOD_OPTIONS} />
              </div>
              <Panel title="New and renewed contracts" note="Median annual rent by lease start month">
                <EChart label="Median rent for new and renewed contracts" option={lineOption(months, [
                  { name: "New", color: SERIES[0], data: trend.map((r) => r.median_rent_new) },
                  { name: "Renewed", color: SERIES[1], data: trend.map((r) => r.median_rent_renewed) },
                ], "AED per year")} />
              </Panel>
              <Panel title="Rental activity" note="Contracts by lease start month. January carries many annual renewals.">
                <EChart label="Monthly rent contracts" option={lineOption(months, [{ name: "Contracts", color: HOME_COLOR[home], data: trend.map((r) => r.contracts) }], "contracts")} />
              </Panel>
              <Panel title="Rent by bedrooms" note="Whole market, last 12 months">
                <Table columns={[{ key: "b", label: "Bedrooms" }, { key: "n", label: "Contracts", numeric: true }, { key: "r", label: "Median rent", numeric: true }, { key: "rn", label: "New contracts", numeric: true }]}
                  rows={bedrooms.data!.rents.filter((b) => b.home_type === home).map((b) => ({
                    b: b.bedrooms === 0 ? "Studio" : b.bedrooms === 5 ? "5 or more" : `${b.bedrooms}`, n: num(b.contracts), r: aed(b.median_rent), rn: aed(b.median_rent_new) }))} />
              </Panel>
              <div className="grid gap-5 lg:grid-cols-2">
                <Panel title="Highest median rents" note="Last 12 months">
                  <EChart height={380} label="Areas with the highest median rent" option={barOption(rent.map((a) => shortName(a.label)), rent.map((a) => a.median_rent!), "AED", HOME_COLOR[home])} />
                </Panel>
                <Panel title="Highest gross rental yields" note="Matched segments, ready homes. Not a net return.">
                  <EChart height={380} label="Areas with the highest gross yield" option={barOption(yields.map((a) => shortName(a.label)), yields.map((a) => a.gross_yield_pct!), "%", HOME_COLOR[home], 1)} />
                </Panel>
              </div>
              <Panel title="High rent, few contracts" note="Areas above the median rent but below the median contract count">
                <Table columns={[{ key: "label", label: "Area" }, { key: "r", label: "Median rent", numeric: true }, { key: "n", label: "Contracts", numeric: true }, { key: "y", label: "Gross yield", numeric: true }]}
                  rows={(() => {
                    const have = list.filter((a) => a.median_rent != null);
                    const mid = (v: number[]) => [...v].sort((a, b) => a - b)[Math.floor(v.length / 2)];
                    const r = mid(have.map((a) => a.median_rent!)), c = mid(have.map((a) => a.contracts));
                    return have.filter((a) => a.median_rent! > r && a.contracts < c).sort((a, b) => b.median_rent! - a.median_rent!)
                      .map((a) => ({ label: a.label, r: aed(a.median_rent), n: num(a.contracts), y: pct(a.gross_yield_pct, 2) }));
                  })()} />
              </Panel>
            </div>
          );
        }}
      </Ready>
    </>
  );
}
