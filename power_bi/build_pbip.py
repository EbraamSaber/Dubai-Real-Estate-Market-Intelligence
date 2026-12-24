"""Generate the Power BI project (PBIP): semantic model, DAX measures and seven report pages.

    python power_bi/build_pbip.py

Data comes from data/processed/powerbi/*.parquet (src/analytics/export.py), the colours from
power_bi/theme/DubaiPremium.json, the map from shared/geography and the photos from shared/assets.
"""
from __future__ import annotations

import json
import shutil
from pathlib import Path

import pyarrow.parquet as pq
from PIL import Image, ImageOps, ImageStat
from shapely.geometry import mapping, shape
from shapely.geometry.polygon import orient

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "data" / "processed" / "powerbi"
OUT = ROOT / "power_bi"
NAME = "Dubai_Real_Estate"
SCHEMA = "https://developer.microsoft.com/json-schemas/fabric"
# blue is one step lighter than on the light website, so that it reads on dark translucent panels
NAVY, CREAM, MIST, GOLD, BLUE, ORANGE = "#0f2438", "#f8f7f3", "#c8d1db", "#c9a45c", "#338ced", "#f47230"
THEME = OUT / "theme" / "DubaiPremium.json"
MAP_FILE = "dubai_areas.json"
BANNERS = {"overview": "skyline", "sales": "businessbay", "rental": "jlt", "investment": "creek",
           "geography": "marina", "forecast": "palm", "method": "downtown_night"}


def write(path: Path, data) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, indent=2, ensure_ascii=False), encoding="utf-8")


# ---------------------------------------------------------------- semantic model

TABLES = ["fact_sale", "fact_rent", "dim_area", "dim_date", "dim_home_type", "dim_bedrooms", "dim_band",
          "area_score", "forecast_line", "forecast_test", "score_sensitivity"]

RELATIONSHIPS = [(fact, column, dim, column) for fact in ("fact_sale", "fact_rent")
                 for dim, column in (("dim_date", "month"), ("dim_area", "area_key"), ("dim_home_type", "home_type"),
                                     ("dim_bedrooms", "bedrooms"), ("dim_band", "band"))]
RELATIONSHIPS += [("area_score", "area_key", "dim_area", "area_key"),
                  ("area_score", "home_type", "dim_home_type", "home_type")]

HIDDEN = {("fact_sale", c) for c in ("month", "area_key", "home_type", "bedrooms", "band")}
HIDDEN |= {("fact_rent", c) for c in ("month", "area_key", "home_type", "bedrooms", "band")}
HIDDEN |= {("area_score", "area_key"), ("area_score", "home_type")}

YIELD = """
VAR Segments =
    FILTER (
        ADDCOLUMNS (
            SUMMARIZE ( fact_sale, dim_area[area_key], dim_home_type[home_type], dim_bedrooms[bedrooms], dim_band[band] ),
            "@Sales", CALCULATE ( COUNTROWS ( fact_sale ), fact_sale[price_ok] = TRUE (), fact_sale[reg_type] = "Ready" ),
            "@Price", CALCULATE ( MEDIAN ( fact_sale[price_aed] ), fact_sale[price_ok] = TRUE (), fact_sale[reg_type] = "Ready" ),
            "@Contracts", CALCULATE ( COUNTROWS ( fact_rent ), fact_rent[rent_ok] = TRUE () ),
            "@Rent", CALCULATE ( MEDIAN ( fact_rent[annual_aed] ), fact_rent[rent_ok] = TRUE () )
        ),
        [@Sales] >= 30 && [@Contracts] >= 30
            && NOT ISBLANK ( dim_bedrooms[bedrooms] ) && NOT ISBLANK ( dim_band[band] ) && dim_band[band] <> ""
    )
RETURN
    DIVIDE ( SUMX ( Segments, DIVIDE ( [@Rent], [@Price] ) * [@Sales] ), SUMX ( Segments, [@Sales] ) )
"""


def last12(measure: str) -> str:
    return f'CALCULATE ( [{measure}], dim_date[period] = "Last 12 months" )'


MEASURES = {
    "fact_sale": [
        ("Sales", "COUNTROWS ( fact_sale )", "#,0", "Qualifying residential sales."),
        ("Sales Value", "CALCULATE ( SUM ( fact_sale[price_aed] ), fact_sale[price_ok] = TRUE () )", '"AED "#,0,,,.0"bn"', "Sum of recorded values that pass price rules."),
        ("Median Sale Price", "CALCULATE ( MEDIAN ( fact_sale[price_aed] ), fact_sale[price_ok] = TRUE () )", '"AED "#,0', "Median recorded sale price."),
        ("Median Price per Sq Ft", "CALCULATE ( MEDIAN ( fact_sale[price_psf] ), fact_sale[psf_ok] = TRUE () )", '"AED "#,0', "Not comparable across years for villas."),
        ("Off-plan Share", 'DIVIDE ( CALCULATE ( COUNTROWS ( fact_sale ), fact_sale[reg_type] = "Off-Plan" ), COUNTROWS ( fact_sale ) )', "0.0%", "Off-plan sales over all sales."),
        ("Median Price Change YoY", 'VAR CurrentValue = CALCULATE ( [Median Sale Price], dim_date[period] = "Last 12 months" )\nVAR PriorValue = CALCULATE ( [Median Sale Price], dim_date[period] = "Previous 12 months" )\nRETURN DIVIDE ( CurrentValue - PriorValue, PriorValue )', "+0.0%;-0.0%", "Headline median change. Not mix-adjusted; the score page holds the like-for-like figure."),
        ("Sales (12M)", last12("Sales"), "#,0", "Last 12 complete months."),
        ("Sales Value (12M)", last12("Sales Value"), '"AED "#,0,,,.0"bn"', "Last 12 complete months."),
        ("Median Sale Price (12M)", last12("Median Sale Price"), '"AED "#,0', "Last 12 complete months."),
        ("Median Price per Sq Ft (12M)", last12("Median Price per Sq Ft"), '"AED "#,0', "Last 12 complete months."),
        ("Off-plan Share (12M)", last12("Off-plan Share"), "0.0%", "Last 12 complete months."),
        ("Area Median Price (12M)", "IF ( [Sales (12M)] >= 30, [Median Sale Price (12M)] )", '"AED "#,0', "Blank below 30 sales."),
        ("Area Price per Sq Ft (12M)", "IF ( [Sales (12M)] >= 30, [Median Price per Sq Ft (12M)] )", '"AED "#,0', "Blank below 30 sales."),
    ],
    "fact_rent": [
        ("Rent Contracts", "COUNTROWS ( fact_rent )", "#,0", "Single-unit residential contracts."),
        ("Median Annual Rent", "CALCULATE ( MEDIAN ( fact_rent[annual_aed] ), fact_rent[rent_ok] = TRUE () )", '"AED "#,0', "Dated by lease start."),
        ("Gross Rental Yield", YIELD.strip(), "0.00%", "Ready homes, matched by area, type, bedrooms and size band; 30 of each. Before all costs. Use with the Last 12 months filter."),
        ("Rent Contracts (12M)", last12("Rent Contracts"), "#,0", "Last 12 complete months."),
        ("Median Annual Rent (12M)", last12("Median Annual Rent"), '"AED "#,0', "Last 12 complete months."),
        ("Gross Rental Yield (12M)", last12("Gross Rental Yield"), "0.00%", "Matches the SQL definition."),
        ("Area Median Rent (12M)", "IF ( [Rent Contracts (12M)] >= 30, [Median Annual Rent (12M)] )", '"AED "#,0', "Blank below 30 contracts."),
    ],
    "dim_area": [
        ("Areas", "COUNTROWS ( dim_area )", "#,0", "Areas in the dataset."),
    ],
    "area_score": [
        ("Opportunity Score", "AVERAGE ( area_score[score] )", "0.0", "Computed in Python; 30/25/20/15/10 weights."),
        ("Area Gross Yield %", "AVERAGE ( area_score[gross_yield_pct] )", "0.00", "Precomputed from SQL."),
        ("Area Price Growth %", "AVERAGE ( area_score[price_growth_pct] )", "0.0", "Like-for-like, from SQL."),
        ("Area Rent Growth %", "AVERAGE ( area_score[rent_growth_pct] )", "0.0", "Like-for-like, from SQL."),
        ("Area Volatility %", "AVERAGE ( area_score[volatility_pct] )", "0.0", "Monthly price volatility, 36 months."),
    ],
    "forecast_line": [
        ("Actual Value", "AVERAGE ( forecast_line[actual] )", "#,0", "Recorded monthly value."),
        ("Forecast Value", "AVERAGE ( forecast_line[forecast] )", "#,0", "Only series that passed backtests."),
        ("Forecast Low (80%)", "AVERAGE ( forecast_line[low_80] )", "#,0", "From past errors."),
        ("Forecast High (80%)", "AVERAGE ( forecast_line[high_80] )", "#,0", "From past errors."),
    ],
}


def column_type(arrow_type) -> tuple[str, str]:
    """(model data type, Power Query type)."""
    text = str(arrow_type)
    if text.startswith("date") or text.startswith("timestamp"):
        return "dateTime", "type date"
    if text.startswith(("int", "uint")):
        return "int64", "Int64.Type"
    if text.startswith(("double", "float", "decimal")):
        return "double", "type number"
    if text == "bool":
        return "boolean", "type logical"
    return "string", "type text"


def model() -> dict:
    tables = []
    for name in TABLES:
        schema = pq.read_schema(DATA / f"{name}.parquet")
        columns, types = [], []
        for field in schema:
            data_type, m_type = column_type(field.type)
            column = {"name": field.name, "dataType": data_type, "sourceColumn": field.name, "summarizeBy": "none"}
            if (name, field.name) in HIDDEN:
                column["isHidden"] = True
            if data_type == "dateTime":
                column["formatString"] = "mmm yyyy"
            if name == "dim_date" and field.name == "month_name":
                column["sortByColumn"] = "month"
            if name == "dim_bedrooms" and field.name == "bedroom_label":
                column["sortByColumn"] = "bedrooms"
            columns.append(column)
            types.append(f'{{"{field.name}", {m_type}}}')
        source = ["let",
                  f'    Source = Parquet.Document(File.Contents(DataFolder & "\\{name}.parquet")),',
                  f"    Typed = Table.TransformColumnTypes(Source, {{{', '.join(types)}}})",
                  "in", "    Typed"]
        table = {"name": name, "columns": columns,
                 "partitions": [{"name": name, "mode": "import", "source": {"type": "m", "expression": source}}]}
        if name in MEASURES:
            table["measures"] = [{"name": n, "expression": e.split("\n"), "formatString": f, "description": d}
                                 for n, e, f, d in MEASURES[name]]
        tables.append(table)
    return {
        "compatibilityLevel": 1567,
        "model": {
            "culture": "en-GB",
            "defaultPowerBIDataSourceVersion": "powerBI_V3",
            "sourceQueryCulture": "en-GB",
            "tables": tables,
            "relationships": [{"name": f"{a}_{b}_{c}", "fromTable": a, "fromColumn": b, "toTable": c, "toColumn": d}
                              for a, b, c, d in RELATIONSHIPS],
            "expressions": [{"name": "DataFolder", "kind": "m", "expression":
                             f'"{DATA}" meta [IsParameterQuery=true, Type="Text", IsParameterQueryRequired=true]'}],
            "annotations": [{"name": "PBI_QueryOrder", "value": json.dumps(["DataFolder", *TABLES])},
                            {"name": "__PBI_TimeIntelligenceEnabled", "value": "0"}],
        },
    }


# ---------------------------------------------------------------- report

def literal(value: str) -> dict:
    return {"expr": {"Literal": {"Value": value}}}


def text_literal(value: str) -> dict:
    return literal("'" + value.replace("'", "''") + "'")


def field(spec: str) -> dict:
    """'table[column]' or 'table.[Measure]'."""
    measure = ".[" in spec
    entity, prop = spec.split(".[") if measure else spec.split("[")
    prop = prop.rstrip("]")
    return {"field": {"Measure" if measure else "Column": {"Expression": {"SourceRef": {"Entity": entity}},
                                                          "Property": prop}},
            "queryRef": f"{entity}.{prop}", "nativeQueryRef": prop}


def visual(kind: str, x: int, y: int, w: int, h: int, title: str | None = None, sort: str | None = None,
           filters: list | None = None, objects: dict | None = None, **roles) -> dict:
    body = {"visualType": kind, "drillFilterOtherVisuals": True}
    if roles:
        state = {role: {"projections": [field(s) for s in specs]} for role, specs in roles.items()}
        body["query"] = {"queryState": state}
        if sort:
            body["query"]["sortDefinition"] = {"sort": [{"field": field(sort)["field"], "direction": "Descending"}],
                                               "isDefaultSort": False}
    if objects:
        body["objects"] = objects
    heading = {"show": literal("true"), "text": text_literal(title)} if title else {"show": literal("false")}
    body["visualContainerObjects"] = {"title": [{"properties": heading}]}
    out = {"position": {"x": x, "y": y, "z": 0, "width": w, "height": h, "tabOrder": 0}, "visual": body}
    if filters:
        out["filterConfig"] = {"filters": filters}
    return out


def solid(colour: str) -> dict:
    return {"solid": {"color": text_literal(colour)}}


def series_colours(column: str, colours: dict[str, str]) -> dict:
    """Pin a colour to each value of a legend column, so a filter cannot repaint a series."""
    entity, prop = column.rstrip("]").split("[")
    left = {"Column": {"Expression": {"SourceRef": {"Entity": entity}}, "Property": prop}}
    return {"dataPoint": [
        {"properties": {"fill": solid(colour)}, "selector": {"data": [{"scopeId": {"Comparison": {
            "ComparisonKind": 0, "Left": left, "Right": {"Literal": {"Value": f"'{value}'"}}}}}]}}
        for value, colour in colours.items()]}


HOMES = series_colours("dim_home_type[home_type]", {"Apartment": BLUE, "Villa": ORANGE})
STATUS = series_colours("fact_sale[reg_type]", {"Off-Plan": GOLD, "Ready": MIST})


def only(column: str, value: str) -> dict:
    entity, prop = column.rstrip("]").split("[")
    return {"name": f"only_{prop}", "type": "Categorical",
            "field": {"Column": {"Expression": {"SourceRef": {"Entity": entity}}, "Property": prop}},
            "filter": {"Version": 2, "From": [{"Name": "t", "Entity": entity, "Type": 0}], "Where": [{"Condition": {"In": {
                "Expressions": [{"Column": {"Expression": {"SourceRef": {"Source": "t"}}, "Property": prop}}],
                "Values": [[{"Literal": {"Value": f"'{value}'"}}]]}}}]}}


def resource(name: str) -> dict:
    return {"expr": {"ResourcePackageItem": {"PackageName": "RegisteredResources", "PackageType": 1, "ItemName": name}}}


def panel(fill: str, transparency: int) -> list:
    return [{"properties": {"show": literal("true"), "color": solid(fill), "transparency": literal(f"{transparency}D")}}]


def gradient(measure: str, low: str, high: str) -> list:
    """Colour each shape by the measure, pale for low and dark for high."""
    stop = lambda colour: {"color": {"Literal": {"Value": f"'{colour}'"}}}
    rule = {"Input": field(measure)["field"], "FillRule": {"linearGradient2": {
        "min": stop(low), "max": stop(high),
        "nullColoringStrategy": {"strategy": {"Literal": {"Value": "'noColor'"}}}}}}
    return [{"properties": {"fill": {"solid": {"color": {"expr": {"FillRule": rule}}}}},
             "selector": {"data": [{"dataViewWildcard": {"matchingOption": 1}}]}}]


def textbox(x: int, y: int, w: int, h: int, paragraphs: list[tuple[str, str]], transparency: int = 22) -> dict:
    content = []
    for text, size in paragraphs:
        style = {"fontSize": size, "color": CREAM}
        if size in ("18pt", "13pt"):
            style["fontFamily"] = "Georgia"
        content.append({"textRuns": [{"value": text, "textStyle": style}]})
    body = {"visualType": "textbox", "drillFilterOtherVisuals": True,
            "objects": {"general": [{"properties": {"paragraphs": content}}]}}
    body["visualContainerObjects"] = {"background": panel(NAVY, transparency)}
    return {"position": {"x": x, "y": y, "z": 0, "width": w, "height": h, "tabOrder": 0}, "visual": body}


def header(title: str, question: str) -> list:
    """Title band; the photograph behind it is the page background."""
    return [textbox(0, 0, 960, 66, [(title, "18pt"), (question, "9pt")], transparency=35)]


def background(page: str) -> dict:
    name = f"{BANNERS[page]}.jpg"
    return {"background": [{"properties": {
        "image": {"image": {"name": text_literal(name), "url": resource(name), "scaling": text_literal("Fill")}},
        "color": solid(NAVY), "transparency": literal("0D")}}],
        "outspace": [{"properties": {"color": solid("#0b1622"), "transparency": literal("0D")}}]}


def slicers(*specs: tuple[str, str], y: int = 72) -> list:
    width = 1240 // len(specs)
    mode = {"data": [{"properties": {"mode": text_literal("Dropdown")}}],
            "header": [{"properties": {"show": literal("false")}}]}  # the title already names the field
    return [visual("slicer", 20 + i * width, y, width - 10, 62, title, objects=dict(mode), Values=[spec])  # each its own copy
            for i, (title, spec) in enumerate(specs)]


SHARED = (("Year", "dim_date[year]"), ("Area", "dim_area[area]"), ("Home type", "dim_home_type[home_type]"),
          ("Bedrooms", "dim_bedrooms[bedroom_label]"), ("Ready / off-plan (sales)", "fact_sale[reg_type]"))


def starting_on(slicer: dict, column: str, value: str) -> dict:
    """A slicer that opens with one value selected; the reader can change it."""
    slicer["visual"]["objects"]["general"] = [{"properties": {"filter": {"filter": only(column, value)["filter"]}}}]
    return slicer


def forecast_slicers() -> list:
    """The forecast chart averages whatever is selected, so it must open on a single measure and series."""
    measure, series = slicers(("Measure", "forecast_line[metric]"), ("Series", "forecast_line[series]"))
    return [starting_on(measure, "forecast_line[metric]", "Annual rent"),
            starting_on(series, "forecast_line[series]", "Dubai apartments")]


def cards(measures: list[str], y: int = 140) -> list:
    width = 1240 // len(measures)
    raw = {"labels": [{"properties": {"labelDisplayUnits": literal("1D")}}]}
    return [visual("card", 20 + i * width, y, width - 10, 88, objects=raw, Values=[m]) for i, m in enumerate(measures)]


def trend(x: int, y: int, w: int, h: int, title: str, measure: str, kind: str = "lineChart",
          series: str = "dim_home_type[home_type]", colours: dict = HOMES) -> dict:
    objects = dict(colours)
    if "[Sales Value]" in measure:  # the number format already scales to billions
        objects["valueAxis"] = [{"properties": {"labelDisplayUnits": literal("1D")}}]
    return visual(kind, x, y, w, h, title, objects=objects, Category=["dim_date[month]"], Series=[series], Y=[measure])


def ranking(x: int, y: int, w: int, h: int, title: str, measure: str) -> dict:
    return visual("clusteredBarChart", x, y, w, h, title, sort=measure, Category=["dim_area[area]"], Y=[measure])


def shape_map(x: int, y: int, w: int, h: int, title: str, measure: str) -> dict:
    packaged = {"geoJson": {"type": text_literal("packaged"), "name": text_literal(MAP_FILE),
                            "content": resource(MAP_FILE)}}
    out = visual("shapeMap", x, y, w, h, title, objects={"shape": [{"properties": {
        "map": packaged, "projectionEnum": text_literal("mercator")}}],
        "dataPoint": gradient(measure, "#cce3fd", "#0e3d7e")},
        Category=["dim_area[area]"], Value=[measure])
    box = out["visual"]["visualContainerObjects"]
    box["background"] = panel(CREAM, 15)
    box["title"][0]["properties"]["fontColor"] = solid(NAVY)
    return out


def credits() -> str:
    used = set(BANNERS.values())
    photos = json.loads((ROOT / "shared" / "assets" / "images.json").read_text(encoding="utf-8"))
    return "Background photographs (Wikimedia Commons, cropped and darkened): " + "; ".join(
        f"{p['subject']} by {p['artist']}, {p['licence']}" for p in photos if p["id"] in used) + "."


def pages() -> list[tuple[str, str, list]]:
    meta = json.loads((ROOT / "shared" / "data" / "meta.json").read_text(encoding="utf-8"))
    coverage = meta["map"]
    overview = [*header("Executive Market Overview",
                        "How active is the market, and what do homes cost to buy and rent? Cards show December 2025 to November 2026."),
                *slicers(SHARED[1], SHARED[2], SHARED[3], SHARED[4]),
                *cards(["fact_sale.[Sales (12M)]", "fact_sale.[Sales Value (12M)]", "fact_sale.[Median Sale Price (12M)]",
                        "fact_rent.[Median Annual Rent (12M)]", "fact_rent.[Gross Rental Yield (12M)]",
                        "fact_sale.[Off-plan Share (12M)]"]),
                trend(20, 236, 790, 236, "Homes sold per month", "fact_sale.[Sales]"),
                ranking(820, 236, 440, 472, "Areas by sales, last 12 months", "fact_sale.[Sales (12M)]"),
                trend(20, 480, 390, 228, "Median sale price (AED)", "fact_sale.[Median Sale Price]"),
                trend(420, 480, 390, 228, "Median annual rent (AED)", "fact_rent.[Median Annual Rent]")]
    sales = [*header("Sales Analysis", "How do activity and prices differ by month, home type, area and ready or off-plan?"),
             *slicers(*SHARED),
             trend(20, 140, 620, 200, "Homes sold per month", "fact_sale.[Sales]"),
             trend(650, 140, 610, 200, "Sales value per month (AED)", "fact_sale.[Sales Value]", "columnChart"),
             trend(20, 348, 620, 190, "Median price per sq ft (AED; villa basis changed in 2026)",
                   "fact_sale.[Median Price per Sq Ft]"),
             trend(650, 348, 610, 190, "Ready and off-plan sales per month", "fact_sale.[Sales]", "columnChart",
                   "fact_sale[reg_type]", STATUS),
             visual("tableEx", 20, 546, 620, 164, "By bedrooms and status, selected period",
                    Values=["dim_bedrooms[bedroom_label]", "fact_sale[reg_type]", "fact_sale.[Sales]",
                            "fact_sale.[Median Sale Price]", "fact_sale.[Median Price per Sq Ft]"]),
             visual("tableEx", 650, 546, 610, 164, "By area, last 12 months", sort="fact_sale.[Sales (12M)]",
                    Values=["dim_area[area]", "fact_sale.[Sales (12M)]", "fact_sale.[Area Median Price (12M)]",
                            "fact_sale.[Median Price Change YoY]", "fact_sale.[Off-plan Share (12M)]"])]
    rental = [*header("Rental Analysis", "What do homes rent for, how are rents moving, and what gross yield do they imply?"),
              *slicers(*SHARED[:4]),
              *cards(["fact_rent.[Rent Contracts (12M)]", "fact_rent.[Median Annual Rent (12M)]",
                      "fact_rent.[Gross Rental Yield (12M)]"]),
              trend(20, 236, 620, 230, "Median annual rent by month (AED)", "fact_rent.[Median Annual Rent]"),
              trend(650, 236, 610, 230, "Rent contracts by month", "fact_rent.[Rent Contracts]", "columnChart"),
              ranking(20, 474, 420, 236, "Median annual rent by area (30+ contracts)", "fact_rent.[Area Median Rent (12M)]"),
              visual("tableEx", 450, 474, 380, 236, "By bedrooms, last 12 months",
                     Values=["dim_bedrooms[bedroom_label]", "fact_rent.[Rent Contracts (12M)]",
                             "fact_rent.[Median Annual Rent (12M)]", "fact_rent.[Gross Rental Yield (12M)]"]),
              visual("tableEx", 840, 474, 420, 236, "Apartments and villas, last 12 months",
                     Values=["dim_home_type[home_type]", "fact_rent.[Rent Contracts (12M)]",
                             "fact_rent.[Median Annual Rent (12M)]", "fact_rent.[Gross Rental Yield (12M)]"])]
    investment = [*header("Investment Opportunities",
                          "A shortlist aid, not a promise of returns. Blank score means insufficient data. Villa rankings are unstable."),
                  *slicers(("Home type", "dim_home_type[home_type]"), ("Area", "dim_area[area]"),
                           ("Cluster profile", "area_score[cluster_name]")),
                  visual("tableEx", 20, 140, 1240, 290, "Opportunity Score and its inputs (score 0 to 100; yield and growth in %)",
                         sort="area_score.[Opportunity Score]",
                         Values=["dim_area[area]", "dim_home_type[home_type]", "area_score.[Opportunity Score]",
                                 "area_score[rank]", "area_score[rank_p05]", "area_score[rank_p95]",
                                 "area_score[rank_6m_earlier]", "area_score.[Area Gross Yield %]",
                                 "area_score.[Area Price Growth %]", "area_score.[Area Rent Growth %]"]),
                  visual("scatterChart", 20, 438, 520, 272, "Price growth (across) against gross yield (up), %",
                         objects=HOMES, Category=["dim_area[area]"], Series=["dim_home_type[home_type]"],
                         X=["area_score.[Area Price Growth %]"], Y=["area_score.[Area Gross Yield %]"]),
                  ranking(550, 438, 340, 272, "Rent growth by area, %", "area_score.[Area Rent Growth %]"),
                  visual("tableEx", 900, 438, 360, 272, "Ranking sensitivity (1 = same order)",
                         Values=["score_sensitivity[scenario]", "score_sensitivity[spearman]",
                                 "score_sensitivity[max_rank_move]"])]
    geography = [*header("Dubai Geographic Analysis",
                         "Where are prices and yields highest? Select a shape to filter the table. Darker blue is higher."),
                 *slicers(("Home type", "dim_home_type[home_type]"), ("Area", "dim_area[area]"),
                          ("Bedrooms", "dim_bedrooms[bedroom_label]")),
                 shape_map(20, 140, 615, 370, "Median price per sq ft, last 12 months (AED)",
                           "fact_sale.[Area Price per Sq Ft (12M)]"),
                 shape_map(645, 140, 615, 370, "Gross rental yield, last 12 months",
                           "fact_rent.[Gross Rental Yield (12M)]"),
                 visual("tableEx", 20, 518, 1240, 150, "Area figures, including areas that are not on the map",
                        sort="fact_sale.[Sales (12M)]",
                        Values=["dim_area[area]", "dim_area[map_kind]", "fact_sale.[Sales (12M)]",
                                "fact_sale.[Area Median Price (12M)]", "fact_sale.[Area Price per Sq Ft (12M)]",
                                "fact_rent.[Area Median Rent (12M)]", "fact_rent.[Gross Rental Yield (12M)]"]),
                 textbox(20, 674, 1240, 40, [(
                     "Shapes are OpenStreetMap boundaries or residential outlines (\u00a9 OpenStreetMap contributors, ODbL); "
                     f"outlines are not official boundaries. {coverage['point']} point-only and {coverage['unmapped']} "
                     "unmapped areas appear in the table only.", "9pt")])]
    forecasting = [*header("Forecasts and Backtests",
                           "Recorded values, forecasts that passed backtests, and how every model did. Apartments only."),
                   *forecast_slicers(),
                   visual("lineChart", 20, 140, 1240, 300, "Recorded, forecast and 80% range (choose one measure and series)",
                          Category=["forecast_line[month]"],
                          Y=["forecast_line.[Actual Value]", "forecast_line.[Forecast Value]", "forecast_line.[Forecast Low (80%)]",
                             "forecast_line.[Forecast High (80%)]"]),
                   visual("tableEx", 20, 448, 940, 262, "Backtest results on unseen months",
                          Values=["forecast_test[metric]", "forecast_test[series]", "forecast_test[horizon]",
                                  "forecast_test[model]", "forecast_test[test_mae]", "forecast_test[naive_test_mae]",
                                  "forecast_test[test_mape]", "forecast_test[verdict]"]),
                   textbox(970, 448, 290, 262, [("How to read this", "13pt"),
                           ("A forecast is published only if it beat a 'no change' guess on two separate past periods and typically missed by 10% or less.", "10pt"),
                           (f"Only {meta['forecastPassed']} of {meta['forecastTests']} tests passed. With this many tests, some passes may be luck. Forecasts are not guarantees.", "10pt")])]
    methodology = [*header("Methodology and Data Quality", "Where the numbers come from and what they cannot show."),
                   textbox(20, 80, 410, 540, [("Sources", "13pt"),
                           ("Sales: Dubai Real Estate Data (dubairealestatedata.com), based on Dubai Land Department open data. Dubai Open Data Licence.", "10pt"),
                           ("Rents and sales cross-check: Data Dubai (datadubai.ae), from Dubai Land Department open data. CC BY 4.0 as stated by the publisher.", "10pt"),
                           ("Official bulk files could not be reached, so these republications are used.", "10pt"),
                           ("Scope", "13pt"),
                           ("Residential apartments and villas only. Villas may include townhouses. No commercial property, land, hotel units or labour camps.", "10pt"),
                           ("Period in this report: January 2015 to November 2026.", "10pt")]),
                   textbox(440, 80, 410, 540, [("Definitions", "13pt"),
                           ("Gross yield = median annual rent / median ready-home price, matched by area, type, bedrooms and size band, 30 records of each. Before service charges, vacancy, financing and fees.", "10pt"),
                           ("Score = 30% price growth, 25% yield, 20% rent growth, 15% activity, 10% stability. The weights are assumptions and the ranking changes with the time window.", "10pt"),
                           ("Limits", "13pt"),
                           ("Villa sizes changed basis in 2026. Rent records have no contract ID and are dated by lease start. Floor, view and condition are unknown.", "10pt")]),
                   visual("tableEx", 860, 80, 400, 150, "Map coverage by type of location",
                          Values=["dim_area[map_kind]", "dim_area.[Areas]"]),
                   visual("tableEx", 860, 238, 400, 382, "Areas not shown on any map", sort="fact_sale.[Sales (12M)]",
                          filters=[only("dim_area[map_kind]", "unmapped")],
                          Values=["dim_area[area]", "fact_sale.[Sales (12M)]"]),
                   textbox(20, 628, 1240, 82, [(credits(), "8pt"),
                           ("Developed by Ebraam Saber. Not endorsed by any government body.", "8pt")])]
    return [("overview", "Market Overview", overview), ("sales", "Sales Analysis", sales),
            ("rental", "Rental Analysis", rental), ("investment", "Investment Opportunities", investment),
            ("geography", "Geographic Analysis", geography), ("forecast", "Forecasts", forecasting),
            ("method", "Methodology & Data Quality", methodology)]


def resources(report_dir: Path) -> list[dict]:
    """Copy the theme, map and banner pictures into the report and describe them."""
    target = report_dir / "StaticResources" / "RegisteredResources"
    target.mkdir(parents=True, exist_ok=True)
    shutil.copyfile(THEME, target / THEME.name)
    items = [{"name": THEME.name, "path": THEME.name, "type": "CustomTheme"}]

    source = json.loads((ROOT / "shared" / "geography" / "areas.geojson").read_text(encoding="utf-8"))
    features = []
    for feature in source["features"]:
        if feature["properties"]["kind"] == "point":
            continue  # a point is a location, never a boundary
        geometry = shape(feature["geometry"])
        # Power BI draws with d3, which expects clockwise outer rings
        rings = [mapping(orient(part, sign=-1.0))["coordinates"] for part in getattr(geometry, "geoms", [geometry])]
        single = len(rings) == 1
        features.append({"type": "Feature", "properties": {"name": feature["properties"]["label"]},
                         "geometry": {"type": "Polygon" if single else "MultiPolygon",
                                      "coordinates": rings[0] if single else rings}})
    write(target / MAP_FILE, {"type": "FeatureCollection", "features": features})
    items.append({"name": MAP_FILE, "path": MAP_FILE, "type": "ShapeMap"})

    for photo in sorted(set(BANNERS.values())):
        picture = Image.open(ROOT / "shared" / "assets" / "images" / f"{photo}.jpg").convert("RGB")
        picture = ImageOps.fit(picture, (1600, 900), Image.LANCZOS)
        veil = min(0.45, max(0.15, 1 - 85 / ImageStat.Stat(picture.convert("L")).mean[0]))
        Image.blend(picture, Image.new("RGB", picture.size, "#0b1622"), veil).save(
            target / f"{photo}.jpg", "JPEG", quality=85, optimize=True)
        items.append({"name": f"{photo}.jpg", "path": f"{photo}.jpg", "type": "Image"})
    return items


def build() -> None:
    model_dir, report_dir = OUT / f"{NAME}.SemanticModel", OUT / f"{NAME}.Report"
    shutil.rmtree(report_dir / "definition", ignore_errors=True)  # generated folders only
    shutil.rmtree(report_dir / "StaticResources", ignore_errors=True)
    write(OUT / f"{NAME}.pbip", {
        "$schema": f"{SCHEMA}/pbip/pbipProperties/1.0.0/schema.json", "version": "1.0",
        "artifacts": [{"report": {"path": f"{NAME}.Report"}}], "settings": {"enableAutoRecovery": True}})
    if (model_dir / "definition").is_dir():
        # Desktop converts the model to TMDL when it saves. Writing model.bim beside it would give the
        # project two models, so the saved one is kept. Delete that folder to regenerate the model here.
        print("model: kept as saved by Power BI Desktop (TMDL)")
    else:
        write(model_dir / "definition.pbism", {"version": "1.0", "settings": {}})
        write(model_dir / "model.bim", model())
    write(report_dir / "definition.pbir", {"version": "4.0", "datasetReference": {
        "byPath": {"path": f"../{NAME}.SemanticModel"}}})
    definition = report_dir / "definition"
    item = f"{SCHEMA}/item/report/definition"
    write(definition / "version.json", {"$schema": f"{item}/versionMetadata/1.0.0/schema.json", "version": "2.0.0"})
    write(definition / "report.json", {
        "$schema": f"{item}/report/1.2.0/schema.json",
        "themeCollection": {
            "baseTheme": {"name": "CY24SU10", "reportVersionAtImport": "5.61", "type": "SharedResources"},
            "customTheme": {"name": THEME.name, "reportVersionAtImport": "5.61", "type": "RegisteredResources"}},
        "resourcePackages": [{"name": "RegisteredResources", "type": "RegisteredResources",
                              "items": resources(report_dir)}],
        "layoutOptimization": "None"})
    order = []
    for key, display, visuals in pages():
        order.append(key)
        folder = definition / "pages" / key
        write(folder / "page.json", {"$schema": f"{item}/page/2.0.0/schema.json", "name": key,
                                     "displayName": display, "displayOption": "FitToPage",
                                     "height": 720, "width": 1280,
                                     "objects": background(key)})
        for number, content in enumerate(visuals):
            name = f"{key}_{number:02d}"
            content["position"]["tabOrder"] = content["position"]["z"] = number * 100
            write(folder / "visuals" / name / "visual.json",
                  {"$schema": f"{item}/visualContainer/2.0.0/schema.json", "name": name, **content})
    write(definition / "pages" / "pages.json", {"$schema": f"{item}/pagesMetadata/1.0.0/schema.json",
                                                "pageOrder": order, "activePageName": order[0]})
    measures = ["# DAX measures", "", "Generated by `build_pbip.py`."]
    for table, items in MEASURES.items():
        for name, expression, _, description in items:
            measures += ["", f"## {name} ({table})", "", description, "", "```dax", f"{name} = {expression}", "```"]
    (OUT / "measures.md").write_text("\n".join(measures) + "\n", encoding="utf-8")
    print(f"wrote {NAME}.pbip with {len(order)} pages")


if __name__ == "__main__":
    build()
