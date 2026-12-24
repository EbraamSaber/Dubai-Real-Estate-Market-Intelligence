import { useMemo, useState, type FC } from "react";
import { CountUp } from "../../shared/components/CountUp";
import { DubaiMap, MAP_METRICS, type MapMetric } from "../../shared/components/DubaiMap";
import { EChart } from "../../shared/components/EChart";
import { KpiCard } from "../../shared/components/KpiCard";
import { AXIS, C, HOME_COLOR, TEXT, TOOLTIP, barOption, lineOption, scatterOption } from "../../shared/design/theme";
import { aed, change, monthName, num, pct, shortName } from "../../shared/lib/format";
import type { Area, HomeType } from "../../shared/lib/types";
import { areas, finding, forecasts, headline, insights, market, meta, photo, photos, photoSrc, screen, shapes, unmapped } from "./data";
import { Cinematic, Credit, delay, Slide } from "./parts";

const now = headline.All.now, before = headline.All.before, flats = headline.Apartment;
const vs = (a: number, b: number) => `${pct(change(a, b), 1, true)} on the year before`;
const asOf = monthName(meta.asOf);
const retrieved = new Date(meta.retrieved).toLocaleDateString("en-GB", { day: "numeric", month: "long", year: "numeric" });
const apartments = areas.filter((a) => a.home_type === "Apartment");
const scored = apartments.filter((a) => a.rank != null).sort((a, b) => a.rank! - b.rank!);
const leaders = apartments.filter((a) => a.gross_yield_pct != null && (a.matched_sales ?? 0) >= 200)
  .sort((a, b) => b.gross_yield_pct! - a.gross_yield_pct!).slice(0, 8);
const fromMonth = (m: string) => m >= "2015-01" && m <= meta.asOf;
const series = (home: HomeType) => market.sales.filter((r) => r.home_type === home && fromMonth(r.month));
const salesMonths = series("Apartment").map((r) => monthName(r.month));

const Cover: FC = () => (
  <Cinematic id="skyline">
    <div className="lux-kicker on-dark reveal">Residential market intelligence</div>
    <h1 className="reveal" style={delay(1)}>Dubai Real Estate<br />Market Intelligence</h1>
    <hr className="lux-rule reveal" style={delay(2)} />
    <p className="reveal" style={delay(3)}>Sales, rents, yields, area ranking and forecast tests<br />Data to {asOf}, retrieved {retrieved}</p>
    <p className="byline reveal" style={delay(4)}>Ebraam Saber</p>
  </Cinematic>
);

const Questions: FC = () => (
  <Slide kicker="The brief" title="Four questions a buyer or developer asks">
    <div className="cols">
      <ol className="numbered">
        {["Where are prices and rents moving?", "Which areas earn more rent for the price?", "How firm is any ranking of areas?", "What can honestly be forecast?"]
          .map((q, i) => <li key={q} className="reveal" style={delay(i)}>{q}</li>)}
      </ol>
      <div className="lux-card prose reveal" style={delay(4)}>
        <h3 className="lux-title">Scope</h3>
        <p>Apartments and villas only. Villas may include townhouses.</p>
        <p>No offices, shops, hotels, industrial property, land or labour camps. Unclear records are set aside.</p>
        <h3 className="lux-title">Built</h3>
        <p>SQL data layer, statistics, Opportunity Score, forecast tests, web dashboard and Power BI project.</p>
      </div>
    </div>
  </Slide>
);

const Data: FC = () => (
  <Slide kicker="Foundation" title="From raw registers to one reproducible layer" takeaway="Every figure in this deck, the website and Power BI comes from the same pipeline.">
    <div className="grid four">
      <KpiCard label="Sales records" value={meta.rawSales} format={(n) => `${num(n / 1e6, 2)}m`} note="1975 to December 2026" />
      <KpiCard label="Home sales kept" value={meta.homeSales} format={(n) => `${num(n / 1e6, 2)}m`} note="after residential rules" />
      <KpiCard label="Rent contracts" value={meta.rawRents} format={(n) => `${num(n / 1e6, 2)}m`} note="from 2010" />
      <KpiCard label="Home rent contracts" value={meta.homeRents} format={(n) => `${num(n / 1e6, 2)}m`} note="single-unit homes" />
    </div>
    <div className="flow">
      {[["Publisher files", "checksummed, never edited"], ["DuckDB SQL", "rules, facts, KPIs"], ["Python", "statistics, score, models"], ["Three products", "slides, website, Power BI"]]
        .map(([a, b], i) => <div key={a} className="reveal" style={delay(i + 3)}><strong>{a}</strong><small>{b}</small></div>)}
    </div>
    <p className="note">Source: Dubai Land Department records republished by Dubai Real Estate Data (sales) and Data Dubai (rents). The official bulk files could not be reached.</p>
  </Slide>
);

const MarketDivider: FC = () => (
  <Cinematic id="downtown_night">
    <div className="lux-kicker on-dark reveal">Part one</div>
    <h2 className="reveal" style={delay(1)}>Market performance</h2>
    <p className="reveal" style={delay(2)}>What sold, what was let, and at what price in the 12 months to {asOf}</p>
  </Cinematic>
);

const Performance: FC = () => (
  <Slide kicker="Market performance" title="The market in the last 12 months" takeaway="December 2025 to November 2026, residential homes">
    <div className="grid four">
      <KpiCard label="Home sales" value={now.sales} format={(n) => num(n)} note={vs(now.sales, before.sales)} />
      <KpiCard label="Sales value" value={now.value} format={aed} note={vs(now.value, before.value)} />
      <KpiCard label="Median sale price" value={now.medianPrice} format={aed} note={vs(now.medianPrice, before.medianPrice)} />
      <KpiCard label="Apartment price per sq ft" value={flats.now.medianPsf} format={(n) => `AED ${num(n)}`} note={vs(flats.now.medianPsf, flats.before.medianPsf)} />
      <KpiCard label="Median annual rent" value={now.medianRent} format={aed} note={vs(now.medianRent, before.medianRent)} />
      <KpiCard label="Rent contracts" value={now.contracts} format={(n) => num(n)} note={vs(now.contracts, before.contracts)} />
      <KpiCard label="Gross rental yield" value={headline.All.yield} format={(n) => pct(n, 2)} note="ready homes, before all costs" />
      <KpiCard label="Off-plan share of sales" value={now.offplan * 100} format={(n) => pct(n)} note={`${pct(before.offplan * 100)} the year before`} />
    </div>
  </Slide>
);

const SalesTrend: FC = () => {
  const option = useMemo(() => lineOption(salesMonths, (["Apartment", "Villa"] as const).map((h) => ({
    name: `${h}s`, color: HOME_COLOR[h], area: h === "Apartment", data: series(h).map((r) => r.sales) })), "homes sold"), []);
  return (
    <Slide kicker="Sales" title="Sales have fallen back from their 2025 peak"
      takeaway={`Homes sold each month. The last 12 months are ${num(Math.abs(change(now.sales, before.sales)))}% below the 12 before.`}>
      <div className="lux-card reveal"><EChart option={option} height={440} label="Monthly home sales, apartments and villas, since 2015" /></div>
    </Slide>
  );
};

const PriceRent: FC = () => {
  const options = useMemo(() => {
    const rents = market.rents.filter((r) => r.home_type === "Apartment" && fromMonth(r.month));
    return [
      lineOption(salesMonths, [{ name: "Price per sq ft", color: C.blue, area: true, data: series("Apartment").map((r) => r.median_psf) }], "AED per sq ft"),
      lineOption(rents.map((r) => monthName(r.month)), [{ name: "Annual rent", color: C.blue, area: true, data: rents.map((r) => r.median_rent) }], "AED per year"),
    ];
  }, []);
  return (
    <Slide kicker="Prices and rents" title="Apartment prices and rents have levelled off" takeaway="Apartments, January 2015 to November 2026, monthly medians">
      <div className="cols even">
        <div className="lux-card reveal" style={delay(0)}><h3 className="lux-title">Median price per sq ft</h3><EChart option={options[0]} height={340} label="Apartment median price per square foot" /></div>
        <div className="lux-card reveal" style={delay(1)}><h3 className="lux-title">Median annual rent</h3><EChart option={options[1]} height={340} label="Apartment median annual rent" /></div>
      </div>
      <p className="note">The mix of homes sold or let affects both. Villa price per sq ft is left out because the size basis changed in 2026.</p>
    </Slide>
  );
};

const PlaceDivider: FC = () => (
  <Cinematic id="marina_beach">
    <div className="lux-kicker on-dark reveal">Part two</div>
    <h2 className="reveal" style={delay(1)}>Where in Dubai</h2>
    <p className="reveal" style={delay(2)}>Area by area: price, rent, yield, growth and ranking</p>
  </Cinematic>
);

const MapSlide: FC = () => {
  const [metric, setMetric] = useState<MapMetric>("median_psf");
  const [home, setHome] = useState<HomeType>("Apartment");
  const counts = meta.map;
  return (
    <div className="page map-page">
      <header className="reveal">
        <div><div className="lux-kicker">Interactive map</div><h2>Explore the areas</h2></div>
        <div className="map-controls">
          <span className="seg">{(["Apartment", "Villa"] as const).map((h) => (
            <button key={h} className="btn btn-ghost" aria-pressed={home === h} onClick={() => setHome(h)}>{h}s</button>))}</span>
          <select className="control" aria-label="Measure" value={metric} onChange={(e) => setMetric(e.target.value as MapMetric)}>
            {Object.entries(MAP_METRICS).map(([k, m]) => <option key={k} value={k}>{m.label}</option>)}
          </select>
        </div>
      </header>
      <DubaiMap shapes={shapes} areas={areas} unmapped={unmapped} home={home} metric={metric} height={500} photos={photos} photoSrc={photoSrc} />
      <p className="note">12 months to {asOf}. {counts.boundary + counts.outline} areas have a shape ({pct(counts.shapeSalesShare * 100, 0)} of sales), {counts.point} a point only, {counts.unmapped} are not mapped.</p>
    </div>
  );
};

const Yields: FC = () => {
  const option = useMemo(() => barOption(leaders.map((a) => shortName(a.label)), leaders.map((a) => a.gross_yield_pct!), "%", C.blue, 1), []);
  return (
    <Slide kicker="Rental yield" title="International City, Studio City and IMPZ lead on yield" takeaway="Apartment areas with at least 200 matched sales">
      <div className="cols wide">
        <div className="lux-card reveal"><EChart option={option} height={400} label="Highest apartment gross yields" /></div>
        <div className="lux-card prose reveal" style={delay(2)}>
          <h3 className="lux-title">By home type</h3>
          <p className="big-figure"><CountUp value={headline.Apartment.yield} format={(n) => pct(n, 1)} /><span>apartments</span></p>
          <p className="big-figure"><CountUp value={headline.Villa.yield} format={(n) => pct(n, 1)} /><span>villas</span></p>
          <p className="note">Gross yield ignores service charges, vacancy, financing and fees. Net return will be lower.</p>
        </div>
      </div>
    </Slide>
  );
};

/** Areas with a verified photograph, best Opportunity Score first. */
const spotlight = () => {
  const out: { area: Area; id: string }[] = [];
  for (const area of scored) {
    const p = photos.find((x) => x.areaKeys.includes(area.area_key));
    if (p) out.push({ area, id: p.id });
    if (out.length === 4) break;
  }
  return out;
};

const Spotlight: FC = () => (
  <Slide kicker="Area comparison" title="Four ranked areas, side by side" takeaway="The highest-scoring apartment areas for which a verified photograph was found">
    <div className="grid four">
      {spotlight().map(({ area, id }, i) => (
        <article key={area.area_key} className="spot lux-card reveal" style={delay(i)}>
          <div className="spot-photo"><img src={photoSrc(photo(id)!)} alt={photo(id)!.subject} /><span>Rank {area.rank} of {scored.length}</span></div>
          <h3 className="lux-title">{shortName(area.label)}</h3>
          <dl>
            <div><dt>Score</dt><dd>{num(area.score, 1)}</dd></div>
            <div><dt>Gross yield</dt><dd>{pct(area.gross_yield_pct, 1)}</dd></div>
            <div><dt>Price per sq ft</dt><dd>AED {num(area.median_psf)}</dd></div>
            <div><dt>Median rent</dt><dd>{aed(area.median_rent)}</dd></div>
            <div><dt>Price change</dt><dd>{pct(area.price_growth_pct, 1, true)}</dd></div>
          </dl>
          <p className="spot-credit">{photo(id)!.artist} · {photo(id)!.licence}</p>
        </article>
      ))}
    </div>
  </Slide>
);

const PriceYield: FC = () => {
  const points = apartments.filter((a) => a.median_psf != null && a.gross_yield_pct != null);
  const option = useMemo(() => scatterOption(points.map((a) => ({ x: a.median_psf!, y: a.gross_yield_pct!, name: shortName(a.label), group: "Apartment areas" })),
    ["Apartment areas"], "Median price per sq ft (AED)", "Gross yield (%)", false), []);
  return (
    <Slide kicker="Tested relationships" title="Dearer areas tend to yield less" takeaway="Each point is an apartment area; hover for its name">
      <div className="cols wide">
        <div className="lux-card reveal"><EChart option={option} height={420} label="Price per square foot against gross yield" /></div>
        <div className="lux-card prose reveal" style={delay(2)}>
          <p>Price per sq ft and yield move in opposite directions (rank correlation <b>{finding(/median_psf and gross_yield_pct[\s\S]*?rho = (-?[\d.]+)/)}</b>, {points.length} areas).</p>
          <p>Off-plan apartments cost <b>{finding(/median off-plan price per sq ft is ([\d.]+%)/)}</b> more per sq ft than ready ones in the same area and bedroom group.</p>
          <p>Rent growth and price growth show no clear link ({finding(/rent_growth_pct and price_growth_pct[\s\S]*?rho = (-?[\d.]+)/)}).</p>
          <p>Rent contracts peak every January, about {finding(/Seasonality of rent contracts[\s\S]*?month 1 \(\+(\d+%)\)/)} above trend.</p>
          <p className="note">Associations, not causes.</p>
        </div>
      </div>
    </Slide>
  );
};

const Ranking: FC = () => (
  <Slide kicker="Opportunity Score" title="Apartment areas to examine first" takeaway="0 to 100, compared among apartment areas">
    <div className="lux-card reveal">
      <table className="data large">
        <thead><tr><th>#</th><th>Area</th><th className="num">Score</th><th className="num">Gross yield</th><th className="num">Price change</th><th className="num">Likely rank range</th><th className="num">Rank 6 months earlier</th></tr></thead>
        <tbody>{scored.slice(0, 6).map((a) => (
          <tr key={a.area_key}><td>{a.rank}</td><td>{shortName(a.label)}</td>
            <td className="num score"><i style={{ width: `${a.score}%` }} /><b>{num(a.score, 1)}</b></td>
            <td className="num">{pct(a.gross_yield_pct, 1)}</td><td className="num">{pct(a.price_growth_pct, 1, true)}</td>
            <td className="num">{num(a.rank_p05)} to {num(a.rank_p95)}</td><td className="num">{num(a.rank_6m_earlier)}</td></tr>))}
        </tbody>
      </table>
    </div>
    <p className="note">Price growth 30%, yield 25%, rent growth 20%, activity 15%, stability 10%. The weights are assumptions. A shortlist for due diligence, not advice to buy.</p>
  </Slide>
);

const Firmness: FC = () => {
  const lowest = Math.min(...insights.sensitivity.map((s) => s.spearman));
  const steady = scored.filter((a) => a.rank! <= 5 && (a.rank_6m_earlier ?? 99) <= 7).map((a) => shortName(a.label));
  const risers = scored.filter((a) => a.rank! <= 5 && (a.rank_6m_earlier ?? 0) >= 20).map((a) => `${shortName(a.label)} (from ${num(a.rank_6m_earlier)})`);
  return (
    <Slide kicker="Reliability" title="The ranking depends more on timing than on weights" takeaway="A rank correlation of 1 would mean no change in order">
      <div className="grid three">
        <KpiCard label="Weights changed by half" value={lowest} format={(n) => `${num(n, 2)} or more`} note="correlation with the baseline" />
        <KpiCard label="Window moved 6 months, apartments" value={insights.timeStability.Apartment} format={(n) => num(n, 2)} note="a noticeable reshuffle" />
        <KpiCard label="Window moved 6 months, villas" value={insights.timeStability.Villa} format={(n) => num(n, 2)} note="too unstable to rely on" />
      </div>
      <p className="lead reveal" style={delay(3)}>{steady.join(" and ")} ranked high in both windows. {risers.join(" and ")} rose recently and is less established.</p>
    </Slide>
  );
};

const Outlook: FC = () => (
  <Cinematic id="creek">
    <div className="lux-kicker on-dark reveal">Part three</div>
    <h2 className="reveal" style={delay(1)}>Outlook and limits</h2>
    <p className="reveal" style={delay(2)}>Only {meta.forecastPassed} of {meta.forecastTests} forecast tests passed</p>
  </Cinematic>
);

const Forecast: FC = () => {
  const out = forecasts.output.find((o) => o.series === "Dubai apartments" && o.metric === "rent_annual" && o.horizon === 6)!;
  const option = useMemo(() => {
    const history = forecasts.history.filter((h) => h.metric === "rent_annual" && h.series === "Dubai apartments");
    const months = [...new Set([...history.map((h) => h.month), out.target])].sort();
    const value = new Map(history.map((h) => [h.month, h.value]));
    return {
      textStyle: TEXT, grid: { left: 8, right: 40, top: 56, bottom: 8, containLabel: true }, legend: { top: 0, left: 0 },
      tooltip: { trigger: "axis" as const, ...TOOLTIP },
      xAxis: { type: "category" as const, data: months.map(monthName), ...AXIS },
      yAxis: { type: "value" as const, name: "AED per year", scale: true, ...AXIS },
      series: [
        { type: "line" as const, name: "Recorded", data: months.map((m) => value.get(m) ?? null), showSymbol: false, color: C.blue },
        { type: "scatter" as const, name: "Forecast with 80% range", symbol: "diamond", symbolSize: 14, color: C.orange,
          data: months.map((m) => (m === out.target ? out.forecast : null)),
          markLine: { symbol: "none", silent: true, label: { show: false }, lineStyle: { color: C.orange, width: 3, type: "solid" as const },
            data: [[{ coord: [monthName(out.target), out.low_80] }, { coord: [monthName(out.target), out.high_80] }]] as never } },
      ],
    };
  }, [out]);
  return (
    <Slide kicker="Forecasting" title={`Only ${meta.forecastPassed} of ${meta.forecastTests} forecast tests passed`}
      takeaway="A forecast is published only if it beats “no change” on two separate past periods">
      <div className="cols wide">
        <div className="lux-card reveal"><EChart option={option} height={400} label="Market apartment rent and six month forecast" /></div>
        <div className="lux-card prose reveal" style={delay(2)}>
          <h3 className="lux-title">Market apartment rent</h3>
          <p className="big-figure"><CountUp value={out.forecast} format={(n) => aed(Math.round(n))} /><span>{monthName(out.target)}</span></p>
          <p>80% range {num(out.low_80)} to {num(out.high_80)}; latest {num(out.latest_actual)}. The range includes today’s level, so it shows no clear direction.</p>
          <p>Market sale price per sq ft did not beat a “no change” guess.</p>
          <p className="note">With this many tests, some passes may be luck.</p>
        </div>
      </div>
    </Slide>
  );
};

const Products: FC = () => (
  <Slide kicker="The product" title="One design, one set of numbers" takeaway="Website and slides share the same data files, map and visual system">
    <div className="cols even">
      {[["overview.jpg", "Web dashboard: market overview"], ["explorer.jpg", "Web dashboard: map explorer"]].map(([file, text], i) => (
        <figure key={file} className="shot reveal" style={delay(i)}>
          {screen(file) ? <img src={screen(file)} alt={text} /> : <div className="missing">Screenshot not generated</div>}
          <figcaption>{text}</figcaption>
        </figure>))}
    </div>
    <p className="note">The Power BI project uses the same map shapes and definitions. Its headline totals and area figures were checked against this data in Power BI Desktop.</p>
  </Slide>
);

const Limits: FC = () => (
  <Slide kicker="Read before acting" title="What this analysis cannot tell you">
    <div className="cols even">
      {[["Records are republished copies; official files were not obtained.", "Rent records have no contract ID and are dated by lease start.", "Villa size records changed basis in 2026."],
        ["Floor, view, condition and unit identity are unknown, so no single-property valuation.", "No service charges or vacancy data, so no net yield.", `${meta.map.unmapped} areas cannot be placed on the map; community outlines are not official boundaries.`]]
        .map((list, col) => (
          <ul key={col} className="marked">{list.map((t, i) => <li key={t} className="reveal" style={delay(col * 3 + i)}>{t}</li>)}</ul>))}
    </div>
  </Slide>
);

const Next: FC = () => (
  <Slide kicker="Recommended" title="Next steps">
    <ol className="numbered">
      {["Shortlist areas, then check each score component, not only the rank.", "Get service charges, vacancy and financing to estimate net yield.",
        "For off-plan: developer record, handover date and payment plan.", "Compare the building with its own recent ready sales.",
        "Replace republished data with official downloads and rerun."].map((t, i) => <li key={t} className="reveal" style={delay(i)}>{t}</li>)}
    </ol>
    <p className="note">Past performance and forecasts do not guarantee returns. Not endorsed by any government body.</p>
  </Slide>
);

const Credits: FC = () => (
  <Slide kicker="Attribution" title="Sources and photographs">
    <div className="credits">
      <p><b>Data:</b> Dubai Land Department records via dubairealestatedata.com (Dubai Open Data Licence) and datadubai.ae (CC BY 4.0). Area shapes © OpenStreetMap contributors (ODbL). Basemap: OpenFreeMap © OpenMapTiles.</p>
      <ul>{photos.map((p) => (
        <li key={p.id}><a href={p.source} target="_blank" rel="noreferrer">{p.subject}</a>: {p.artist}, <a href={p.licenceUrl || p.source} target="_blank" rel="noreferrer">{p.licence}</a></li>))}
      </ul>
      <p className="note">Photographs were resized and cropped for layout. They illustrate the places named; they are not evidence for any figure.</p>
    </div>
    <Credit id="none" />
  </Slide>
);

export const SLIDES: { id: string; title: string; body: FC; tone?: string }[] = [
  { id: "cover", title: "Cover", body: Cover, tone: "dark" },
  { id: "questions", title: "Four questions", body: Questions },
  { id: "data", title: "Data and pipeline", body: Data },
  { id: "part-market", title: "Market performance", body: MarketDivider, tone: "dark" },
  { id: "performance", title: "The last 12 months", body: Performance },
  { id: "sales", title: "Sales trend", body: SalesTrend },
  { id: "price-rent", title: "Prices and rents", body: PriceRent },
  { id: "part-place", title: "Where in Dubai", body: PlaceDivider, tone: "dark" },
  { id: "map", title: "Interactive map", body: MapSlide },
  { id: "yields", title: "Yield leaders", body: Yields },
  { id: "spotlight", title: "Area comparison", body: Spotlight },
  { id: "price-yield", title: "Price against yield", body: PriceYield },
  { id: "ranking", title: "Opportunity Score", body: Ranking },
  { id: "firmness", title: "Ranking reliability", body: Firmness },
  { id: "part-outlook", title: "Outlook and limits", body: Outlook, tone: "dark" },
  { id: "forecast", title: "Forecast tests", body: Forecast },
  { id: "products", title: "The product", body: Products },
  { id: "limits", title: "Limitations", body: Limits },
  { id: "next", title: "Next steps", body: Next },
  { id: "credits", title: "Sources and photographs", body: Credits },
];
