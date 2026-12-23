"""Build the self-contained HTML presentation from the project database and screenshots."""
from __future__ import annotations

import base64
import io
from html import escape
from pathlib import Path

import duckdb
from PIL import Image

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "presentation" / "Dubai_Real_Estate_Market_Intelligence.html"
BLUE, ORANGE = "#257de0", "#f47230"
INK, MUTED, GRID = "#0f2438", "#5d6670", "#e4e4e4"

con = duckdb.connect(str(ROOT / "data" / "processed" / "dubai.duckdb"), read_only=True)


def rows(sql: str) -> list[tuple]:
    return con.execute(sql).fetchall()


def one(sql: str):
    return rows(sql)[0][0]


# ---------- charts (inline SVG, hover text through <title>) ----------

def nice_ticks(low: float, high: float, count: int = 4) -> list[float]:
    raw = (high - low) / count
    power = 10 ** (len(str(int(raw))) - 1) if raw >= 1 else 1
    step = next(m * power for m in (1, 2, 2.5, 5, 10) if m * power >= raw)
    start = step * int(low // step)
    ticks = [start]
    while ticks[-1] < high:
        ticks.append(ticks[-1] + step)
    return ticks


def text(x, y, content, size=13, fill=MUTED, anchor="start", weight=400) -> str:
    return (f'<text x="{x:.1f}" y="{y:.1f}" font-size="{size}" fill="{fill}" text-anchor="{anchor}" '
            f'font-weight="{weight}">{escape(str(content))}</text>')


def line_chart(dates, series, width, height, fmt, zero=True, forecast=None) -> str:
    left, right, top, bottom = 68, 110, 14, 30
    values = [v for _, _, data in series for v in data if v is not None]
    if forecast:
        values += list(forecast[1:])
    ticks = nice_ticks(0 if zero else min(values), max(values))
    n = len(dates) + (6 if forecast else 0)
    x = lambda i: left + i * (width - left - right) / (n - 1)
    y = lambda v: top + (ticks[-1] - v) * (height - top - bottom) / (ticks[-1] - ticks[0])
    out = [f'<svg viewBox="0 0 {width} {height}" width="{width}" height="{height}" role="img">']
    for t in ticks:
        out.append(f'<line x1="{left}" x2="{width - right}" y1="{y(t):.1f}" y2="{y(t):.1f}" stroke="{GRID}"/>')
        out.append(text(left - 8, y(t) + 4, fmt(t), anchor="end"))
    for i, d in enumerate(dates):
        if d.month == 1 and d.year % 2 == 1:
            out.append(text(x(i), height - 8, d.year, anchor="middle"))
    for name, colour, data in series:
        points = " ".join(f"{x(i):.1f},{y(v):.1f}" for i, v in enumerate(data) if v is not None)
        out.append(f'<polyline points="{points}" fill="none" stroke="{colour}" stroke-width="2" stroke-linejoin="round"/>')
        for i, v in enumerate(data):
            if v is not None:
                out.append(f'<circle cx="{x(i):.1f}" cy="{y(v):.1f}" r="5" fill="transparent">'
                           f'<title>{name}, {dates[i]:%b %Y}: {v:,.0f}</title></circle>')
        out.append(f'<circle cx="{x(len(data) - 1):.1f}" cy="{y(data[-1]):.1f}" r="4" fill="{colour}"/>')
        if not forecast and len(series) > 1:
            out.append(text(x(len(data) - 1) + 10, y(data[-1]) + 5, name, size=14, fill=INK))
    if forecast:
        label, mid, low, high = forecast
        fx = x(n - 1)
        out.append(f'<line x1="{fx}" x2="{fx}" y1="{y(low):.1f}" y2="{y(high):.1f}" stroke="{ORANGE}" stroke-width="3"/>')
        out.append(f'<circle cx="{fx}" cy="{y(mid):.1f}" r="6" fill="{ORANGE}" stroke="#fff" stroke-width="2">'
                   f'<title>{label}: {mid:,.0f} (80% range {low:,.0f} to {high:,.0f})</title></circle>')
        out.append(text(fx + 12, y(mid) + 5, "Forecast", size=14, fill=INK))
    return "".join(out) + "</svg>"


def bar_chart(labels, values, width, row, colour, fmt, label_width=250) -> str:
    height = row * len(values) + 4
    scale = (width - label_width - 70) / max(values)
    out = [f'<svg viewBox="0 0 {width} {height}" width="{width}" height="{height}" role="img">']
    for i, (name, value) in enumerate(zip(labels, values)):
        y, length, h = i * row + 4, value * scale, min(18, row - 8)
        out.append(text(label_width - 10, y + h - 4, name, size=14, fill=INK, anchor="end"))
        out.append(f'<path d="M{label_width},{y} h{length - 4:.1f} q4,0 4,4 v{h - 8} q0,4 -4,4 h{4 - length:.1f} z" '
                   f'fill="{colour}"><title>{escape(name)}: {fmt(value)}</title></path>')
        out.append(text(label_width + length + 8, y + h - 4, fmt(value), size=14, fill=INK))
    return "".join(out) + "</svg>"


def scatter(points, width, height) -> str:
    left, right, top, bottom = 58, 20, 24, 46
    xs, ys = nice_ticks(min(p[0] for p in points), max(p[0] for p in points)), nice_ticks(3, max(p[1] for p in points))
    x = lambda v: left + (v - xs[0]) * (width - left - right) / (xs[-1] - xs[0])
    y = lambda v: top + (ys[-1] - v) * (height - top - bottom) / (ys[-1] - ys[0])
    out = [f'<svg viewBox="0 0 {width} {height}" width="{width}" height="{height}" role="img">']
    for t in ys:
        out.append(f'<line x1="{left}" x2="{width - right}" y1="{y(t):.1f}" y2="{y(t):.1f}" stroke="{GRID}"/>')
        out.append(text(left - 8, y(t) + 4, f"{t:g}%", anchor="end"))
    for t in xs:
        out.append(text(x(t), height - 26, f"{t:,.0f}", anchor="middle"))
    out.append(text((left + width - right) / 2, height - 6, "Median price per sq ft (AED)", anchor="middle"))
    out.append(text(left - 40, 12, "Gross yield"))
    for px, py, name in points:
        out.append(f'<circle cx="{x(px):.1f}" cy="{y(py):.1f}" r="6" fill="{BLUE}" stroke="#fff" stroke-width="2">'
                   f'<title>{escape(name)}: AED {px:,.0f} per sq ft, {py:.2f}%</title></circle>')
    return "".join(out) + "</svg>"


def image(name: str, crop_height: int, width: int = 1100) -> str:
    """Top part of a dashboard screenshot, embedded as JPEG."""
    picture = Image.open(ROOT / "visuals" / "dashboard" / name).convert("RGB")
    picture = picture.crop((0, 0, picture.width, min(crop_height, picture.height)))
    picture = picture.resize((width, round(picture.height * width / picture.width)), Image.LANCZOS)
    buffer = io.BytesIO()
    picture.save(buffer, "JPEG", quality=84)
    return "data:image/jpeg;base64," + base64.b64encode(buffer.getvalue()).decode()


# ---------- figures from the database ----------

WINDOW = "month BETWEEN DATE '{}' AND DATE '{}'"
NOW, BEFORE = WINDOW.format("2025-12-01", "2026-11-01"), WINDOW.format("2024-12-01", "2025-11-01")


def sales_figures(where: str):
    return rows(f"""SELECT count(*), sum(price_aed) FILTER (price_ok), median(price_aed) FILTER (price_ok),
        median(price_psf) FILTER (psf_ok AND home_type = 'Apartment'), avg((reg_type = 'Off-Plan')::INT)
        FROM fact_sale WHERE {where}""")[0]


def rent_figures(where: str):
    return rows(f"SELECT count(*), median(annual_aed) FILTER (rent_ok) FROM fact_rent WHERE {where}")[0]


now, before = sales_figures(NOW), sales_figures(BEFORE)
rent_now, rent_before = rent_figures(NOW), rent_figures(BEFORE)
assert now[0] == 142101 and rent_now[0] == 596483, "database no longer matches the reports; revise the wording"

change = lambda a, b: f"{(a / b - 1) * 100:+.1f}%"
yield_all, yield_apt, yield_villa = (
    one(f"""SELECT 100 * sum(rent / price * sales) / sum(sales) FROM yield_segment {w}""")
    for w in ("", "WHERE home_type = 'Apartment'", "WHERE home_type = 'Villa'"))
assert f"{yield_all:.2f}" == "6.49", yield_all

monthly = {home: rows(f"""SELECT month, sales FROM sales_market_month WHERE home_type = '{home}'
    AND month BETWEEN DATE '2015-01-01' AND DATE '2026-11-01' ORDER BY month""") for home in ("Apartment", "Villa")}
dates = [r[0] for r in monthly["Apartment"]]
sales_chart = line_chart(dates, [("Apartments", BLUE, [r[1] for r in monthly["Apartment"]]),
                                 ("Villas", ORANGE, [r[1] for r in monthly["Villa"]])],
                         1160, 440, lambda v: f"{v:,.0f}")


def apartment_series(table: str, column: str):
    data = rows(f"""SELECT month, {column} FROM {table} WHERE home_type = 'Apartment'
        AND month BETWEEN DATE '2015-01-01' AND DATE '2026-11-01' ORDER BY month""")
    return [r[0] for r in data], [r[1] for r in data]


psf_dates, psf = apartment_series("sales_market_month", "median_psf")
rent_dates, rent = apartment_series("rent_market_month", "median_rent")
psf_chart = line_chart(psf_dates, [("Price per sq ft", BLUE, psf)], 570, 340, lambda v: f"{v:,.0f}", zero=False)
rent_chart = line_chart(rent_dates, [("Annual rent", BLUE, rent)], 570, 340, lambda v: f"{v / 1000:,.0f}k", zero=False)

top_yield = rows("""SELECT split_part(k.label, ' (', 1), y.gross_yield_pct FROM yield_area y
    JOIN area_kpi k USING (area_key, home_type) WHERE y.matched_sales >= 200 AND y.home_type = 'Apartment'
    ORDER BY y.gross_yield_pct DESC LIMIT 8""")
yield_chart = bar_chart([r[0] for r in top_yield], [r[1] for r in top_yield], 760, 44, BLUE, lambda v: f"{v:.1f}%", 330)

points = rows("""SELECT median_psf, gross_yield_pct, label FROM area_kpi
    WHERE home_type = 'Apartment' AND median_psf IS NOT NULL AND gross_yield_pct IS NOT NULL""")
assert len(points) == 41, len(points)
price_yield = scatter(points, 640, 430)

findings = " ".join(r[0] for r in rows("SELECT finding FROM stat_findings"))
for quoted in ("38.4%", "29.4% to 45.5%", "-0.73", "-0.06", "0.91", "+35%"):
    assert quoted in findings, quoted

scores = rows("""SELECT split_part(label, ' (', 1), score, gross_yield_pct, price_growth_pct, rank_p05, rank_p95,
    rank_6m_earlier FROM score_area WHERE home_type = 'Apartment' ORDER BY rank LIMIT 6""")
score_rows = "".join(
    f"<tr><td>{i}</td><td class='l'>{escape(a)}</td><td><b>{s:.0f}</b></td><td>{y:.1f}%</td><td>{g:+.1f}%</td>"
    f"<td>{lo:.0f} to {hi:.0f}</td><td>{e:.0f}</td></tr>"
    for i, (a, s, y, g, lo, hi, e) in enumerate(scores, 1))
lowest_rho = one("SELECT min(spearman) FROM score_sensitivity")

tests, passed = rows("SELECT count(*), sum(reliable::INT) FROM forecast_selection")[0]
assert (tests, passed) == (40, 7), (tests, passed)
target, mid, low, high, latest = rows("""SELECT target, forecast, low_80, high_80, latest_actual FROM forecast_output
    WHERE series = 'Dubai apartments' AND metric = 'rent_annual' AND horizon = 6""")[0]
recent = [(d, v) for d, v in zip(rent_dates, rent) if d.year >= 2019]
forecast_chart = line_chart([d for d, _ in recent], [("Recorded", BLUE, [v for _, v in recent])], 760, 400,
                            lambda v: f"{v / 1000:,.0f}k", zero=False,
                            forecast=(f"{target:%b %Y}", mid, low, high))

total_sales, total_rents = one("SELECT count(*) FROM stg_sale"), one("SELECT count(*) FROM stg_rent")
home_sales = one("SELECT count(*) FROM sale_classified WHERE scope_status = 'home'")
home_rents = one("SELECT count(*) FROM rent_classified WHERE scope_status = 'home'")


# ---------- slides ----------

def tile(label, value, note) -> str:
    return f"<div class='tile'><span>{label}</span><strong>{value}</strong><em>{note}</em></div>"


def slide(title: str, body: str, takeaway: str = "", kind: str = "") -> str:
    head = f"<header><h2>{title}</h2>{f'<p>{takeaway}</p>' if takeaway else ''}</header>"
    return f"<section class='slide {kind}'>{head}<div class='body'>{body}</div></section>"


slides = [
    f"""<section class='slide cover'><p class='kicker'>Residential market analysis</p>
    <h1>Dubai Real Estate<br>Market Intelligence</h1>
    <p class='sub'>Sales, rents, yields, area ranking and forecast tests<br>Data to November 2026, retrieved 24 December 2026</p>
    <p class='by'>Ebraam Saber</p></section>""",

    slide("Four questions a buyer or developer asks", """<div class='cols'>
    <ol class='big'><li>Where are prices and rents moving?</li><li>Which areas earn more rent for the price?</li>
    <li>How firm is any ranking of areas?</li><li>What can honestly be forecast?</li></ol>
    <div class='panel'><h3>Scope</h3><p>Apartments and villas only. Villas may include townhouses.</p>
    <p>No offices, shops, hotels, industrial property, land or labour camps. Unclear records are set aside.</p>
    <h3>Built</h3><p>SQL data layer, statistics, score, forecast tests, web dashboard and Power BI project files.</p></div></div>"""),

    slide("From raw registers to one reproducible layer", f"""<div class='tiles four'>
    {tile("Sales records", f"{total_sales / 1e6:.2f}m", "1975 to December 2026")}
    {tile("Home sales kept", f"{home_sales / 1e6:.2f}m", "after residential rules")}
    {tile("Rent contracts", f"{total_rents / 1e6:.2f}m", "from 2010")}
    {tile("Home rent contracts", f"{home_rents / 1e6:.2f}m", "single-unit homes")}</div>
    <div class='flow'><div>Publisher files<small>checksummed, never edited</small></div><i></i>
    <div>DuckDB SQL<small>rules, facts, KPIs</small></div><i></i>
    <div>Python<small>statistics, score, models</small></div><i></i>
    <div>Dashboard and Power BI<small>shared definitions</small></div></div>
    <p class='note'>Source: Dubai Land Department records republished by Dubai Real Estate Data (sales) and Data Dubai (rents).
    The official bulk files could not be reached.</p>"""),

    slide("The market in the last 12 months", f"""<div class='tiles four'>
    {tile("Home sales", f"{now[0]:,}", change(now[0], before[0]) + " on the year before")}
    {tile("Sales value", f"AED {now[1] / 1e9:.1f}bn", change(now[1], before[1]))}
    {tile("Median sale price", f"AED {now[2] / 1e6:.2f}m", change(now[2], before[2]))}
    {tile("Apartment price per sq ft", f"AED {now[3]:,.0f}", change(now[3], before[3]))}
    {tile("Median annual rent", f"AED {rent_now[1]:,.0f}", change(rent_now[1], rent_before[1]))}
    {tile("Rent contracts", f"{rent_now[0]:,}", change(rent_now[0], rent_before[0]))}
    {tile("Gross rental yield", f"{yield_all:.2f}%", "ready homes, before all costs")}
    {tile("Off-plan share of sales", f"{now[4] * 100:.1f}%", f"{before[4] * 100:.1f}% the year before")}</div>""",
          "December 2025 to November 2026"),

    slide("Sales have fallen back from their 2025 peak", sales_chart,
          f"Homes sold each month. The last 12 months are {abs(now[0] / before[0] - 1) * 100:.0f}% below the 12 before."),

    slide("Apartment prices and rents have levelled off", f"""<div class='cols even'>
    <div><h3>Median price per sq ft (AED)</h3>{psf_chart}</div>
    <div><h3>Median annual rent (AED)</h3>{rent_chart}</div></div>
    <p class='note'>Monthly medians. The mix of homes sold or let affects both. Villa price per sq ft is left out because the
    size basis changed in 2026.</p>""", "Apartments, January 2015 to November 2026"),

    slide("International City, Studio City and IMPZ lead on yield", f"""<div class='cols wide'>{yield_chart}
    <div class='panel'><h3>By home type</h3><p><b>{yield_apt:.1f}%</b> apartments<br><b>{yield_villa:.1f}%</b> villas</p>
    <p>Gross yield ignores service charges, vacancy, financing and fees. Net return will be lower.</p></div></div>""",
          "Areas with at least 200 matched sales"),

    slide("Dearer areas tend to yield less", f"""<div class='cols wide'>{price_yield}
    <div class='panel'><h3>Tested associations</h3><p>Price per sq ft and yield move in opposite directions (rank correlation
    <b>-0.73</b>, 41 areas).</p><p>Off-plan apartments cost <b>38%</b> more per sq ft than ready ones in the same area and
    bedroom group (95% range 29% to 45%).</p><p>Rent growth and price growth show no clear link (-0.06).</p>
    <p>Rent contracts peak every January, about 35% above trend.</p><p class='note'>Associations, not causes.</p></div></div>""",
          "Each point is an apartment area"),

    slide("Apartment areas to examine first", f"""<table><thead><tr><th>#</th><th class='l'>Area</th><th>Score</th>
    <th>Gross yield</th><th>Price change</th><th>Likely rank range</th><th>Rank 6 months earlier</th></tr></thead>
    <tbody>{score_rows}</tbody></table>
    <p class='note'>Score: price growth 30%, yield 25%, rent growth 20%, activity 15%, stability 10%. The weights are
    assumptions. This is a shortlist for due diligence, not advice to buy.</p>""",
          "Opportunity Score, 0 to 100, compared among apartment areas"),

    slide("The ranking depends more on timing than on weights", f"""<div class='tiles three'>
    {tile("Weights changed by half", f"{lowest_rho:.2f} or more", "rank correlation with the baseline")}
    {tile("Window moved 6 months, apartments", "0.75", "noticeable reshuffle")}
    {tile("Window moved 6 months, villas", "0.49", "too unstable to rely on")}</div>
    <p class='lead'>Jumeirah Village Triangle and Jabal Ali First ranked high in both windows.
    Down Town Jabal Ali rose from 26th and International City Phase 3 from 21st: recent movers, less established.</p>""",
          "A value of 1 would mean no change in order"),

    slide(f"Only {passed} of {tests} forecast tests passed", f"""<div class='cols wide'>{forecast_chart}
    <div class='panel'><h3>Market apartment rent</h3><p><b>AED {mid:,.0f}</b> in {target:%B %Y}<br>
    80% range {low:,.0f} to {high:,.0f}<br>latest {latest:,.0f}</p>
    <p>The range includes today's level, so it does not show a clear direction.</p>
    <p>Market sale price per sq ft did not beat a &ldquo;no change&rdquo; guess.</p>
    <p class='note'>With this many tests, some passes may be luck.</p></div></div>""",
          "A forecast is published only if it beats &ldquo;no change&rdquo; on two separate past periods"),

    slide("Web dashboard: eight pages", f"""<div class='shots'>
    <figure><img src='{image("desktop_overview.png", 960)}' alt='Market overview page'><figcaption>Market overview</figcaption></figure>
    <figure><img src='{image("desktop_explorer.png", 960)}' alt='Market explorer page with map'><figcaption>Market explorer</figcaption></figure></div>""",
          "Runs locally from precomputed files; not published"),

    slide("What this analysis cannot tell you", """<div class='cols even'><ul class='big'>
    <li>Records are republished copies; official files were not obtained.</li>
    <li>Rent records have no contract ID and are dated by lease start.</li>
    <li>Villa size records changed basis in 2026.</li></ul><ul class='big'>
    <li>Floor, view, condition and unit identity are unknown, so no single-property valuation.</li>
    <li>No service charges or vacancy data, so no net yield.</li>
    <li>The Power BI report is generated but not yet opened or validated.</li></ul></div>"""),

    slide("Next steps", """<ol class='big'>
    <li>Shortlist areas, then check each score component, not only the rank.</li>
    <li>Get service charges, vacancy and financing to estimate net yield.</li>
    <li>For off-plan: developer record, handover date and payment plan.</li>
    <li>Compare the building with its own recent ready sales.</li>
    <li>Replace republished data with official downloads and rerun.</li></ol>
    <p class='note'>Past performance and forecasts do not guarantee returns. Not endorsed by any government body.
    Boundaries &copy; OpenStreetMap contributors.</p>"""),
]

CSS = """
*{box-sizing:border-box;margin:0;padding:0}
html,body{height:100%;background:#0b1622;font-family:"Segoe UI",system-ui,sans-serif;color:#0f2438;overflow:hidden}
.slide{position:absolute;left:50%;top:50%;width:1280px;height:720px;background:#f8f7f3;padding:44px 60px;display:none;flex-direction:column;
  transform:translate(-50%,-50%) scale(var(--s,1))}
.slide.on{display:flex}
header h2{font-size:34px;font-weight:650;letter-spacing:-.3px}
header p{margin-top:6px;font-size:18px;color:#5d6670}
.body{flex:1;display:flex;flex-direction:column;justify-content:center;min-height:0}
h3{font-size:16px;margin-bottom:8px}
.cover{background:#0f2438;color:#fff;justify-content:center;padding-left:96px}
.cover h1{font-size:64px;line-height:1.1;margin:14px 0 26px}
.cover .kicker{font-size:18px;text-transform:uppercase;letter-spacing:3px;color:#c9a45c}
.cover .sub{font-size:21px;line-height:1.6;color:#c8d1db}
.cover .by{margin-top:56px;font-size:24px;border-top:2px solid #c9a45c;padding-top:16px;width:320px}
.tiles{display:grid;gap:18px}.four{grid-template-columns:repeat(4,1fr)}.three{grid-template-columns:repeat(3,1fr)}
.tile{background:#fff;border:1px solid #e3e0d8;border-radius:10px;padding:22px}
.tile span{display:block;font-size:14px;text-transform:uppercase;color:#5d6670;min-height:38px}
.tile strong{display:block;font-size:34px;margin:6px 0;font-variant-numeric:tabular-nums}
.tile em{font-style:normal;font-size:15px;color:#5d6670}
.cols{display:grid;grid-template-columns:1fr 1fr;gap:40px;align-items:center}
.cols.wide{grid-template-columns:auto 1fr}
.panel{background:#fff;border:1px solid #e3e0d8;border-radius:10px;padding:24px;font-size:17px;line-height:1.5}
.panel p{margin-bottom:12px}.panel h3{margin-top:4px}
ol.big,ul.big{padding-left:28px;font-size:23px;line-height:1.4}.big li{margin-bottom:22px}
.note{margin-top:18px;font-size:15px;color:#5d6670;line-height:1.5}
.lead{margin-top:34px;font-size:22px;line-height:1.5}
.flow{display:flex;align-items:center;margin-top:44px}
.flow div{flex:1;background:#0f2438;color:#fff;border-radius:10px;padding:20px;font-size:18px;text-align:center;min-height:100px}
.flow small{display:block;margin-top:8px;font-size:14px;color:#c8d1db}
.flow i{width:34px;height:3px;background:#c9a45c}
table{width:100%;border-collapse:collapse;background:#fff;font-size:18px;font-variant-numeric:tabular-nums}
th,td{padding:13px 14px;text-align:right;border-bottom:1px solid #e7e4dc}th{font-size:14px;color:#5d6670}
.l{text-align:left}
.shots{display:grid;grid-template-columns:1fr 1fr;gap:24px}
figure img{width:100%;height:auto;border:1px solid #d8d5cd;border-radius:8px}
figcaption{margin-top:8px;font-size:15px;color:#5d6670}
nav{position:fixed;right:16px;bottom:12px;display:flex;gap:8px;align-items:center;color:#c8d1db;font-size:14px}
nav button{background:#1d3147;color:#fff;border:0;border-radius:6px;padding:8px 14px;cursor:pointer;font:inherit}
nav button:focus-visible{outline:2px solid #c9a45c}
#bar{position:fixed;left:0;top:0;height:3px;background:#c9a45c}
@media print{@page{size:1280px 720px;margin:0}
  html,body{overflow:visible;height:auto;background:none}
  *{-webkit-print-color-adjust:exact;print-color-adjust:exact}
  .slide{position:relative;left:0;top:0;transform:none;display:flex;break-after:page}
  nav,#bar{display:none}}
"""

SCRIPT = """
const slides=[...document.querySelectorAll('.slide')];let at=0;
function show(i){at=Math.max(0,Math.min(slides.length-1,i));slides.forEach((s,n)=>s.classList.toggle('on',n===at));
 document.getElementById('count').textContent=(at+1)+' / '+slides.length;
 document.getElementById('bar').style.width=((at+1)/slides.length*100)+'%';history.replaceState(null,'','#'+(at+1));}
function fit(){document.documentElement.style.setProperty('--s',Math.min(innerWidth/1280,innerHeight/720));}
addEventListener('resize',fit);
addEventListener('keydown',e=>{
 if(['ArrowRight','ArrowDown','PageDown',' '].includes(e.key)){e.preventDefault();show(at+1)}
 else if(['ArrowLeft','ArrowUp','PageUp'].includes(e.key)){e.preventDefault();show(at-1)}
 else if(e.key==='Home')show(0);else if(e.key==='End')show(slides.length-1);
 else if(e.key==='f')document.documentElement.requestFullscreen();});
let x0=null;addEventListener('touchstart',e=>x0=e.touches[0].clientX);
addEventListener('touchend',e=>{const d=e.changedTouches[0].clientX-x0;if(Math.abs(d)>50)show(at+(d<0?1:-1))});
document.getElementById('prev').onclick=()=>show(at-1);document.getElementById('next').onclick=()=>show(at+1);
fit();show((parseInt(location.hash.slice(1))||1)-1);
"""

OUT.write_text(
    "<!DOCTYPE html>\n<html lang='en'><head><meta charset='utf-8'>"
    "<meta name='viewport' content='width=device-width,initial-scale=1'>"
    f"<title>Dubai Real Estate Market Intelligence</title><style>{CSS}</style></head><body>"
    "<div id='bar'></div>" + "".join(slides) +
    "<nav><button id='prev' aria-label='Previous slide'>&#8592;</button><span id='count'></span>"
    f"<button id='next' aria-label='Next slide'>&#8594;</button></nav><script>{SCRIPT}</script></body></html>",
    encoding="utf-8")
print(OUT, f"{OUT.stat().st_size / 1e6:.2f} MB", len(slides), "slides")
