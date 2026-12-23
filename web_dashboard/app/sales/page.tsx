"use client";

import { useState } from "react";
import { EChart } from "../../../shared/components/EChart";
import { HOME_COLOR, barOption, lineOption } from "../../../shared/design/theme";
import { HOME_OPTIONS, Hero, PERIOD_OPTIONS, Panel, Ready, Segmented, Select, Table, since } from "@/components/ui";
import { useData, type Area, type Bedrooms, type HomeType, type Meta, type SeriesPoint } from "@/lib/data";
import { aed, monthName, num, pct, shortName } from "@/lib/format";

export default function Sales() {
  const areas = useData<Area[]>("areas.json");
  const series = useData<SeriesPoint[]>("series.json");
  const bedrooms = useData<Bedrooms>("bedrooms.json");
  const [home, setHome] = useState<HomeType>("Apartment");
  const [area, setArea] = useState("");
  const meta = useData<Meta>("meta.json");
  const [period, setPeriod] = useState("all");

  return (
    <>
      <Hero photo="businessbay" kicker="Sales" title="Sales Intelligence" question="How do sale prices and activity differ by area, home type, size and ready or off-plan status?" />
      <Ready loads={[areas, series, bedrooms, meta]}>
        {() => {
          const list = areas.data!.filter((a) => a.home_type === home && a.sales > 0);
          const selected = list.find((a) => a.area_key === area) ?? list[0];
          const start = since(period, meta.data!.asOf);
          const points = series.data!.filter((s) => s.area_key === selected.area_key && s.home_type === home && s.month >= start && s.month <= meta.data!.asOf);
          const months = points.map((p) => monthName(p.month));
          const perSqft = home === "Apartment";
          const priceData = points.map((p) => (perSqft ? p.psf : p.price));
          const growth = list.filter((a) => a.price_growth_pct != null).sort((a, b) => b.price_growth_pct! - a.price_growth_pct!);
          const beds = bedrooms.data!.sales.filter((b) => b.home_type === home);
          const growthRows = (rows: Area[]) => rows.map((a) => ({ label: a.label, g: pct(a.price_growth_pct, 1, true), n: num(a.sales) }));
          const growthColumns = [{ key: "label", label: "Area" }, { key: "g", label: "Change", numeric: true }, { key: "n", label: "Sales", numeric: true }];
          return (
            <div className="space-y-5">
              <div className="flex flex-wrap gap-4">
                <Segmented label="Home type" value={home} onChange={setHome} options={HOME_OPTIONS} />
                <Select label="Area" value={selected.area_key} onChange={setArea} options={list.map((a) => ({ value: a.area_key, label: a.label }))} />
                <Segmented label="Time period" value={period} onChange={setPeriod} options={PERIOD_OPTIONS} />
              </div>
              <div className="grid gap-5 lg:grid-cols-2">
                <Panel title={`Sales per month: ${selected.label}`} note="Registered sales; area series start in 2019">
                  <EChart label="Monthly sales count" option={lineOption(months, [{ name: "Sales", color: HOME_COLOR[home], data: points.map((p) => p.sales) }], "sales")} />
                </Panel>
                <Panel title={perSqft ? "Median price per sq ft" : "Median sale price"} note="Months with fewer than 10 sales are left blank">
                  <EChart label="Monthly median price" option={lineOption(months, [{ name: "Price", color: HOME_COLOR[home], data: priceData }], perSqft ? "AED per sq ft" : "AED")} />
                </Panel>
              </div>
              <Panel title="Ready versus off-plan by bedrooms" note="Whole market, last 12 months. Different projects and locations sit in each group.">
                <Table
                  columns={[{ key: "b", label: "Bedrooms" }, { key: "r", label: "Status" }, { key: "n", label: "Sales", numeric: true },
                    { key: "p", label: "Median price", numeric: true }, { key: "s", label: "AED / sq ft", numeric: true }]}
                  rows={beds.map((b) => ({ b: b.bedrooms === 0 ? "Studio" : b.bedrooms === 5 ? "5 or more" : `${b.bedrooms}`, r: b.reg_type,
                    n: num(b.sales), p: aed(b.median_price), s: perSqft ? num(b.median_psf) : "not comparable" }))}
                />
              </Panel>
              <Panel title="Highest median sale prices" note="Last 12 months">
                <EChart height={380} label="Areas with the highest median sale price"
                  option={(() => { const t = [...list].filter((a) => a.median_price).sort((a, b) => b.median_price! - a.median_price!).slice(0, 10);
                    return barOption(t.map((a) => shortName(a.label)), t.map((a) => a.median_price!), "AED", HOME_COLOR[home]); })()} />
              </Panel>
              <div className="grid gap-5 lg:grid-cols-2">
                <Panel title="Strongest price growth" note="Like-for-like by bedrooms and ready or off-plan. New projects can still distort results.">
                  <Table columns={growthColumns} rows={growthRows(growth.filter((a) => a.price_growth_pct! > 0).slice(0, 10))} />
                </Panel>
                <Panel title="Price declines" note="Same method, areas that fell">
                  <Table columns={growthColumns} rows={growthRows(growth.filter((a) => a.price_growth_pct! < 0).reverse().slice(0, 10))} />
                </Panel>
              </div>
            </div>
          );
        }}
      </Ready>
    </>
  );
}
