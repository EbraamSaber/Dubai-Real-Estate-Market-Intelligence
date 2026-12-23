"use client";

import Link from "next/link";
import { useState } from "react";
import { EChart } from "../../shared/components/EChart";
import { KpiCard } from "../../shared/components/KpiCard";
import { HOME_COLOR, barOption, lineOption } from "../../shared/design/theme";
import { Hero, PERIOD_OPTIONS, Panel, Ready, Segmented, since } from "@/components/ui";
import { useData, type Area, type Headline, type Market, type Meta, type Photo } from "@/lib/data";
import { aed, change, monthName, num, pct, shortName } from "@/lib/format";

export default function Overview() {
  const meta = useData<Meta>("meta.json");
  const headline = useData<Headline>("headline.json");
  const market = useData<Market>("market.json");
  const areas = useData<Area[]>("areas.json");
  const photos = useData<Photo[]>("images.json");
  const [period, setPeriod] = useState("all");

  return (
    <>
      <Hero tall photo="skyline" kicker="Residential market intelligence" title="Dubai's home market, area by area"
        question="How active is the market, what do homes cost to buy and rent, and where should a buyer look first?" />
      <Ready loads={[meta, headline, market, areas, photos]}>
        {() => {
          const { now, before } = headline.data!.All;
          const flat = headline.data!.Apartment;
          const note = (a: number, b: number) => `${pct(change(a, b), 1, true)} against the previous 12 months`;
          const start = since(period, meta.data!.asOf);
          const months = [...new Set(market.data!.sales.map((s) => s.month))].filter((m) => m >= start && m <= meta.data!.asOf).sort();
          const pick = <T extends { month: string; home_type: string }>(rows: T[], home: string, key: keyof T) => {
            const map = new Map(rows.filter((r) => r.home_type === home).map((r) => [r.month, r[key] as number]));
            return months.map((m) => map.get(m) ?? null);
          };
          const pair = <T extends { month: string; home_type: string }>(rows: T[], key: keyof T) =>
            (["Apartment", "Villa"] as const).map((h) => ({ name: `${h}s`, color: HOME_COLOR[h], data: pick(rows, h, key) }));
          const labels = months.map(monthName);
          const top = [...areas.data!].sort((a, b) => b.sales - a.sales).slice(0, 10);
          const spotlight = areas.data!.filter((a) => a.home_type === "Apartment" && a.rank != null).sort((a, b) => a.rank! - b.rank!)
            .map((a) => ({ a, p: photos.data!.find((p) => p.areaKeys.includes(a.area_key)) })).filter((x) => x.p).slice(0, 4);
          return (
            <div className="space-y-6">
              <p className="text-sm text-muted">Headline figures cover the 12 months to {monthName(meta.data!.asOf)}. Data retrieved {meta.data!.retrieved}.</p>
              <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
                <KpiCard label="Home sales" value={now.sales} format={(n) => num(n)} note={note(now.sales, before.sales)} />
                <KpiCard label="Sales value" value={now.value} format={aed} note={note(now.value, before.value)} />
                <KpiCard label="Median sale price" value={now.medianPrice} format={aed} note={note(now.medianPrice, before.medianPrice)} />
                <KpiCard label="Apartment price per sq ft" value={flat.now.medianPsf} format={(n) => `AED ${num(n)}`} note={`${note(flat.now.medianPsf, flat.before.medianPsf)}. Villas omitted: size basis changed.`} />
                <KpiCard label="Median annual rent" value={now.medianRent} format={aed} note={note(now.medianRent, before.medianRent)} />
                <KpiCard label="Gross rental yield" value={headline.data!.All.yield} format={(n) => pct(n, 2)} note="Matched segments, ready homes. Before all costs." />
                <KpiCard label="Off-plan share of sales" value={now.offplan * 100} format={(n) => pct(n)} note={`${pct(before.offplan * 100)} a year earlier`} />
                <KpiCard label="Rent contracts" value={now.contracts} format={(n) => num(n)} note={note(now.contracts, before.contracts)} />
              </div>

              <section>
                <div className="flex flex-wrap items-end justify-between gap-3 mb-3">
                  <div><div className="lux-kicker">Ranked and photographed</div><h2 className="font-serif text-2xl">Apartment areas to examine first</h2></div>
                  <Link href="/investment/" className="btn">All rankings</Link>
                </div>
                <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
                  {spotlight.map(({ a, p }) => (
                    <Link key={a.area_key} href={`/explorer/?area=${encodeURIComponent(a.area_key)}`} className="lux-card group overflow-hidden" style={{ padding: 0 }}>
                      <div className="h-40 overflow-hidden"><img src={`/images/${p!.file}`} alt={p!.subject} loading="lazy" className="h-full w-full object-cover transition-transform duration-700 group-hover:scale-105" /></div>
                      <div className="p-4">
                        <div className="chip gold">Rank {a.rank} · score {num(a.score, 1)}</div>
                        <div className="lux-title mt-2">{shortName(a.label)}</div>
                        <div className="lux-note">Yield {pct(a.gross_yield_pct, 1)} · AED {num(a.median_psf)} per sq ft · price {pct(a.price_growth_pct, 1, true)}</div>
                        <div className="lux-note">Photo: {p!.artist}, {p!.licence}</div>
                      </div>
                    </Link>
                  ))}
                </div>
              </section>

              <Segmented label="Time period for the charts" value={period} onChange={setPeriod} options={PERIOD_OPTIONS} />
              <Panel title="Homes sold each month" note="Registered sales"
                table={{ columns: [{ key: "m", label: "Month" }, { key: "a", label: "Apartments", numeric: true }, { key: "v", label: "Villas", numeric: true }],
                  rows: months.map((m, i) => ({ m: monthName(m), a: num(pick(market.data!.sales, "Apartment", "sales")[i]), v: num(pick(market.data!.sales, "Villa", "sales")[i]) })).reverse() }}>
                <EChart option={lineOption(labels, pair(market.data!.sales, "sales"), "sales")} label="Monthly home sales for apartments and villas" />
              </Panel>
              <div className="grid gap-5 lg:grid-cols-2">
                <Panel title="Median sale price" note="AED, by month. The mix of homes sold affects this.">
                  <EChart option={lineOption(labels, pair(market.data!.sales, "median_price"), "AED")} label="Monthly median sale price" />
                </Panel>
                <Panel title="Median annual rent" note="AED per year, by lease start month">
                  <EChart option={lineOption(labels, pair(market.data!.rents, "median_rent"), "AED per year")} label="Monthly median annual rent" />
                </Panel>
              </div>
              <Panel title="Areas with the most sales" note="Home sales in the last 12 months, by area and home type">
                <EChart height={380} label="Ten areas with the most home sales" option={barOption(top.map((a) => `${shortName(a.label)} · ${a.home_type}`), top.map((a) => a.sales), "sales")} />
              </Panel>
            </div>
          );
        }}
      </Ready>
    </>
  );
}
