"use client";

import { useMemo } from "react";
import { Chart, HOME_COLOR, barOption, lineOption } from "@/components/Chart";
import { Kpi, PageTitle, Panel, Ready } from "@/components/ui";
import { useData, type Area, type Headline, type Market, type Meta } from "@/lib/data";
import { aed, change, monthName, num, pct } from "@/lib/format";

export default function Overview() {
  const meta = useData<Meta>("meta.json");
  const headline = useData<Headline>("headline.json");
  const market = useData<Market>("market.json");
  const areas = useData<Area[]>("areas.json");

  const charts = useMemo(() => {
    if (!market.data) return null;
    const months = [...new Set(market.data.sales.map((s) => s.month))].filter((m) => m >= "2015-01");
    const pick = <T extends { month: string; home_type: string }>(rows: T[], home: string, key: keyof T) => {
      const map = new Map(rows.filter((r) => r.home_type === home).map((r) => [r.month, r[key] as number]));
      return months.map((m) => map.get(m) ?? null);
    };
    const pair = <T extends { month: string; home_type: string }>(rows: T[], key: keyof T) =>
      ["Apartment", "Villa"].map((h) => ({ name: `${h}s`, color: HOME_COLOR[h], data: pick(rows, h, key) }));
    const labels = months.map(monthName);
    return {
      sales: lineOption(labels, pair(market.data.sales, "sales"), "sales"),
      price: lineOption(labels, pair(market.data.sales, "median_price"), "AED"),
      rent: lineOption(labels, pair(market.data.rents, "median_rent"), "AED per year"),
      salesTable: { columns: [{ key: "m", label: "Month" }, { key: "a", label: "Apartments", numeric: true }, { key: "v", label: "Villas", numeric: true }],
        rows: months.map((m, i) => ({ m: monthName(m), a: num(pick(market.data!.sales, "Apartment", "sales")[i]), v: num(pick(market.data!.sales, "Villa", "sales")[i]) })).reverse() },
    };
  }, [market.data]);

  return (
    <>
      <PageTitle title="Market Overview" question="How active is Dubai's residential market, and what do homes cost to buy and rent?" />
      <Ready loads={[meta, headline, market, areas]}>
        {() => {
          const { now, before } = headline.data!.All;
          const flat = headline.data!.Apartment;
          const note = (a: number, b: number) => `${pct(change(a, b), 1, true)} against the previous 12 months`;
          const top = [...areas.data!].sort((a, b) => b.sales - a.sales).slice(0, 10);
          return (
            <div className="space-y-5">
              <p className="text-sm text-muted">
                Headline figures cover the 12 months to {monthName(meta.data!.asOf)}. Data retrieved {meta.data!.retrieved}.
              </p>
              <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
                <Kpi label="Home sales" value={num(now.sales)} note={note(now.sales, before.sales)} />
                <Kpi label="Sales value" value={aed(now.value)} note={note(now.value, before.value)} />
                <Kpi label="Median sale price" value={aed(now.medianPrice)} note={note(now.medianPrice, before.medianPrice)} />
                <Kpi label="Apartment price per sq ft" value={`AED ${num(flat.now.medianPsf)}`} note={`${note(flat.now.medianPsf, flat.before.medianPsf)}. Villas omitted: size basis changed.`} />
                <Kpi label="Median annual rent" value={aed(now.medianRent)} note={note(now.medianRent, before.medianRent)} />
                <Kpi label="Gross rental yield" value={pct(headline.data!.All.yield, 2)} note="Matched segments, ready homes. Before all costs." />
                <Kpi label="Off-plan share of sales" value={pct(now.offplan * 100)} note={`${pct(before.offplan * 100)} a year earlier`} />
                <Kpi label="Rent contracts" value={num(now.contracts)} note={note(now.contracts, before.contracts)} />
              </div>
              <Panel title="Homes sold each month" note="Registered sales, January 2015 onwards" table={charts!.salesTable}>
                <Chart option={charts!.sales} label="Monthly home sales for apartments and villas" />
              </Panel>
              <div className="grid gap-5 lg:grid-cols-2">
                <Panel title="Median sale price" note="AED, by month. The mix of homes sold affects this.">
                  <Chart option={charts!.price} label="Monthly median sale price" />
                </Panel>
                <Panel title="Median annual rent" note="AED per year, by lease start month">
                  <Chart option={charts!.rent} label="Monthly median annual rent" />
                </Panel>
              </div>
              <Panel title="Areas with the most sales" note="Home sales in the last 12 months, by area and home type">
                <Chart height={340} label="Ten areas with the most home sales"
                  option={barOption(top.map((a) => `${a.label} · ${a.home_type}`), top.map((a) => a.sales), "sales")} />
              </Panel>
            </div>
          );
        }}
      </Ready>
    </>
  );
}
