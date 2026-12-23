"""Generate the Power BI project (PBIP): semantic model, DAX measures and six report pages.

    python power_bi/build_pbip.py

Data comes from data/processed/powerbi/*.parquet, written by src/analytics/export.py.
"""
from __future__ import annotations

import json
import shutil
from pathlib import Path

import pyarrow.parquet as pq

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "data" / "processed" / "powerbi"
OUT = ROOT / "power_bi"
NAME = "Dubai_Real_Estate"
SCHEMA = "https://developer.microsoft.com/json-schemas/fabric"
NAVY, BLUE, ORANGE = "#0F2436", "#257DE0", "#F47230"


def write(path: Path, data) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, indent=2, ensure_ascii=False), encoding="utf-8")


# ---------------------------------------------------------------- semantic model

TABLES = ["fact_sale", "fact_rent", "dim_area", "dim_date", "dim_home_type", "dim_bedrooms", "dim_band",
          "area_score", "forecast_line", "forecast_test"]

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
        ("Median Price Change YoY", 'VAR Now = CALCULATE ( [Median Sale Price], dim_date[period] = "Last 12 months" )\nVAR Before = CALCULATE ( [Median Sale Price], dim_date[period] = "Previous 12 months" )\nRETURN DIVIDE ( Now - Before, Before )', "+0.0%;-0.0%", "Headline median change. Not mix-adjusted; the score page holds the like-for-like figure."),
        ("Sales (12M)", last12("Sales"), "#,0", "Last 12 complete months."),
        ("Sales Value (12M)", last12("Sales Value"), '"AED "#,0,,,.0"bn"', "Last 12 complete months."),
        ("Median Sale Price (12M)", last12("Median Sale Price"), '"AED "#,0', "Last 12 complete months."),
        ("Median Price per Sq Ft (12M)", last12("Median Price per Sq Ft"), '"AED "#,0', "Last 12 complete months."),
        ("Off-plan Share (12M)", last12("Off-plan Share"), "0.0%", "Last 12 complete months."),
    ],
    "fact_rent": [
        ("Rent Contracts", "COUNTROWS ( fact_rent )", "#,0", "Single-unit residential contracts."),
        ("Median Annual Rent", "CALCULATE ( MEDIAN ( fact_rent[annual_aed] ), fact_rent[rent_ok] = TRUE () )", '"AED "#,0', "Dated by lease start."),
        ("Gross Rental Yield", YIELD.strip(), "0.00%", "Ready homes, matched by area, type, bedrooms and size band; 30 of each. Before all costs. Use with the Last 12 months filter."),
        ("Rent Contracts (12M)", last12("Rent Contracts"), "#,0", "Last 12 complete months."),
        ("Median Annual Rent (12M)", last12("Median Annual Rent"), '"AED "#,0', "Last 12 complete months."),
        ("Gross Rental Yield (12M)", last12("Gross Rental Yield"), "0.00%", "Matches the SQL definition."),
    ],
    "area_score": [
        ("Opportunity Score", "AVERAGE ( area_score[score] )", "0.0", "Computed in Python; 30/25/20/15/10 weights."),
        ("Area Gross Yield %", "AVERAGE ( area_score[gross_yield_pct] )", "0.00", "Precomputed from SQL."),
        ("Area Price Growth %", "AVERAGE ( area_score[price_growth_pct] )", "0.0", "Like-for-like, from SQL."),
        ("Area Rent Growth %", "AVERAGE ( area_score[rent_growth_pct] )", "0.0", "Like-for-like, from SQL."),
        ("Area Volatility %", "AVERAGE ( area_score[volatility_pct] )", "0.0", "Monthly price volatility, 36 months."),
    ],
    "forecast_line": [
        ("Actual", "AVERAGE ( forecast_line[actual] )", "#,0", "Recorded monthly value."),
        ("Forecast", "AVERAGE ( forecast_line[forecast] )", "#,0", "Only series that passed backtests."),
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
           filters: list | None = None, **roles) -> dict:
    body = {"visualType": kind, "drillFilterOtherVisuals": True}
    if roles:
        state = {role: {"projections": [field(s) for s in specs]} for role, specs in roles.items()}
        body["query"] = {"queryState": state}
        if sort:
            body["query"]["sortDefinition"] = {"sort": [{"field": field(sort)["field"], "direction": "Descending"}],
                                               "isDefaultSort": False}
    if title:
        body["visualContainerObjects"] = {"title": [{"properties": {
            "show": literal("true"), "text": text_literal(title)}}]}
    out = {"position": {"x": x, "y": y, "z": 0, "width": w, "height": h, "tabOrder": 0}, "visual": body}
    if filters:
        out["filterConfig"] = {"filters": filters}
    return out


def textbox(x: int, y: int, w: int, h: int, paragraphs: list[tuple[str, str]]) -> dict:
    content = [{"textRuns": [{"value": text, "textStyle": {"fontSize": size, "color": NAVY}}]}
               for text, size in paragraphs]
    return {"position": {"x": x, "y": y, "z": 0, "width": w, "height": h, "tabOrder": 0},
            "visual": {"visualType": "textbox", "drillFilterOtherVisuals": True,
                       "objects": {"general": [{"properties": {"paragraphs": content}}]}}}


def title_box(title: str, question: str) -> dict:
    return textbox(20, 8, 1240, 58, [(title, "18pt"), (question + "  |  Developed by Ebraam Saber", "9pt")])


def slicers(*specs: tuple[str, str], y: int = 70) -> list:
    width = 1240 // len(specs)
    return [visual("slicer", 20 + i * width, y, width - 10, 64, title, Values=[spec])
            for i, (title, spec) in enumerate(specs)]


SHARED = (("Year", "dim_date[year]"), ("Area", "dim_area[area]"), ("Home type", "dim_home_type[home_type]"),
          ("Bedrooms", "dim_bedrooms[bedroom_label]"), ("Ready / off-plan (sales)", "fact_sale[reg_type]"))


def cards(measures: list[str], y: int) -> list:
    width = 1240 // len(measures)
    return [visual("card", 20 + i * width, y, width - 10, 92, None, Values=[m]) for i, m in enumerate(measures)]


def pages() -> list[tuple[str, str, list]]:
    overview = [title_box("Market Overview", "How active is the market, and what do homes cost to buy and rent? Cards show the last 12 months."),
                *slicers(SHARED[1], SHARED[2], SHARED[3], SHARED[4]),
                *cards(["fact_sale.[Sales (12M)]", "fact_sale.[Sales Value (12M)]", "fact_sale.[Median Sale Price (12M)]",
                        "fact_sale.[Median Price per Sq Ft (12M)]", "fact_rent.[Median Annual Rent (12M)]",
                        "fact_rent.[Gross Rental Yield (12M)]"], 142),
                visual("lineChart", 20, 244, 760, 230, "Home sales by month", Category=["dim_date[month]"],
                       Series=["dim_home_type[home_type]"], Y=["fact_sale.[Sales]"]),
                visual("clusteredBarChart", 790, 244, 470, 466, "Areas by sales (select a year)", sort="fact_sale.[Sales]",
                       Category=["dim_area[area]"], Y=["fact_sale.[Sales]"]),
                visual("lineChart", 20, 482, 375, 228, "Median sale price", Category=["dim_date[month]"],
                       Series=["dim_home_type[home_type]"], Y=["fact_sale.[Median Sale Price]"]),
                visual("lineChart", 405, 482, 375, 228, "Median annual rent", Category=["dim_date[month]"],
                       Series=["dim_home_type[home_type]"], Y=["fact_rent.[Median Annual Rent]"])]
    sales = [title_box("Sales Analysis", "How do prices and activity differ by area, type, bedrooms and ready or off-plan?"),
             *slicers(*SHARED),
             visual("lineChart", 20, 142, 620, 260, "Median price per sq ft by month", Category=["dim_date[month]"],
                    Series=["dim_home_type[home_type]"], Y=["fact_sale.[Median Price per Sq Ft]"]),
             visual("clusteredBarChart", 650, 142, 610, 260, "Median sale price by area", sort="fact_sale.[Median Sale Price]",
                    Category=["dim_area[area]"], Y=["fact_sale.[Median Sale Price]"]),
             visual("tableEx", 20, 410, 760, 300, "By bedrooms and status",
                    Values=["dim_bedrooms[bedroom_label]", "fact_sale[reg_type]", "fact_sale.[Sales]",
                            "fact_sale.[Median Sale Price]", "fact_sale.[Median Price per Sq Ft]"]),
             visual("tableEx", 790, 410, 470, 300, "Activity and price change",
                    Values=["dim_area[area]", "fact_sale.[Sales (12M)]", "fact_sale.[Median Price Change YoY]",
                            "fact_sale.[Off-plan Share (12M)]"])]
    rental = [title_box("Rental Analysis", "What do homes rent for, how are rents moving, and what gross yield do they imply?"),
              *slicers(*SHARED[:4]),
              visual("lineChart", 20, 142, 620, 270, "Median annual rent by month", Category=["dim_date[month]"],
                     Series=["dim_home_type[home_type]"], Y=["fact_rent.[Median Annual Rent]"]),
              visual("lineChart", 650, 142, 610, 270, "Rent contracts by month", Category=["dim_date[month]"],
                     Series=["dim_home_type[home_type]"], Y=["fact_rent.[Rent Contracts]"]),
              visual("tableEx", 20, 420, 620, 290, "By bedrooms, last 12 months",
                     Values=["dim_bedrooms[bedroom_label]", "fact_rent.[Rent Contracts (12M)]",
                             "fact_rent.[Median Annual Rent (12M)]", "fact_rent.[Gross Rental Yield (12M)]"]),
              visual("tableEx", 650, 420, 610, 290, "By area, last 12 months",
                     Values=["dim_area[area]", "fact_rent.[Rent Contracts (12M)]", "fact_rent.[Median Annual Rent (12M)]",
                             "fact_rent.[Gross Rental Yield (12M)]"])]
    investment = [title_box("Investment Intelligence", "A shortlist aid, not a promise of returns. Blank score = insufficient data. Villa rankings are unstable."),
                  *slicers(("Home type", "dim_home_type[home_type]"), ("Area", "dim_area[area]"),
                           ("Cluster profile", "area_score[cluster_name]")),
                  visual("tableEx", 20, 142, 1240, 300, "Opportunity Score and its inputs", sort="area_score.[Opportunity Score]",
                         Values=["dim_area[area]", "dim_home_type[home_type]", "area_score.[Opportunity Score]",
                                 "area_score[rank]", "area_score[rank_p05]", "area_score[rank_p95]",
                                 "area_score.[Area Gross Yield %]", "area_score.[Area Price Growth %]",
                                 "area_score.[Area Rent Growth %]", "area_score.[Area Volatility %]"]),
                  visual("scatterChart", 20, 450, 800, 260, "Gross yield against price growth", Category=["dim_area[area]"],
                         Series=["dim_home_type[home_type]"], X=["area_score.[Area Price Growth %]"],
                         Y=["area_score.[Area Gross Yield %]"]),
                  visual("clusteredBarChart", 830, 450, 430, 260, "Price volatility by area", sort="area_score.[Area Volatility %]",
                         Category=["dim_area[area]"], Y=["area_score.[Area Volatility %]"])]
    forecasting = [title_box("Forecasting & Insights", "Recorded values, forecasts that passed backtests, and how every model did. Apartments only."),
                   *slicers(("Measure", "forecast_line[metric]"), ("Series", "forecast_line[series]")),
                   visual("lineChart", 20, 142, 1240, 300, "Recorded, forecast and 80% range", Category=["forecast_line[month]"],
                          Y=["forecast_line.[Actual]", "forecast_line.[Forecast]", "forecast_line.[Forecast Low (80%)]",
                             "forecast_line.[Forecast High (80%)]"]),
                   visual("tableEx", 20, 450, 940, 260, "Backtest results on unseen months",
                          Values=["forecast_test[metric]", "forecast_test[series]", "forecast_test[horizon]",
                                  "forecast_test[model]", "forecast_test[test_mae]", "forecast_test[naive_test_mae]",
                                  "forecast_test[test_mape]", "forecast_test[verdict]"]),
                   textbox(970, 450, 290, 260, [("How to read this", "12pt"),
                           ("A forecast is published only if it beat a 'no change' guess on two separate past periods and typically missed by 10% or less.", "10pt"),
                           ("Most series failed. With many tests, some passes may be luck. Forecasts are not guarantees.", "10pt")])]
    methodology = [title_box("Data Quality & Methodology", "Where the numbers come from and what they cannot show."),
                   textbox(20, 80, 610, 630, [("Sources", "14pt"),
                           ("Sales: Dubai Real Estate Data (dubairealestatedata.com), based on Dubai Land Department open data. Dubai Open Data Licence.", "11pt"),
                           ("Rents and sales cross-check: Data Dubai (datadubai.ae), from Dubai Land Department open data. CC BY 4.0 as stated by the publisher.", "11pt"),
                           ("Official bulk files could not be reached, so these republications are used.", "11pt"),
                           ("Scope", "14pt"),
                           ("Residential apartments and villas only. Villas may include townhouses. No commercial property, land, hotel units or labour camps.", "11pt")]),
                   textbox(650, 80, 610, 630, [("Rules", "14pt"),
                           ("Gross yield = median annual rent / median ready-home price, matched segments, 30 records of each. Not net of costs.", "11pt"),
                           ("Score = 30% price growth, 25% yield, 20% rent growth, 15% activity, 10% stability. Weights are assumptions.", "11pt"),
                           ("Limits", "14pt"),
                           ("Villa sizes changed basis in 2026. Rent records have no contract ID and are dated by lease start. Floor, view and condition are unknown.", "11pt"),
                           ("Power BI measures have not yet been reconciled with SQL until the refresh check in power_bi/README.md is done.", "11pt")])]
    return [("overview", "Market Overview", overview), ("sales", "Sales Analysis", sales),
            ("rental", "Rental Analysis", rental), ("investment", "Investment Intelligence", investment),
            ("forecast", "Forecasting & Insights", forecasting), ("method", "Data Quality & Methodology", methodology)]


def build() -> None:
    model_dir, report_dir = OUT / f"{NAME}.SemanticModel", OUT / f"{NAME}.Report"
    shutil.rmtree(report_dir / "definition", ignore_errors=True)  # generated folder only
    write(OUT / f"{NAME}.pbip", {
        "$schema": f"{SCHEMA}/pbip/pbipProperties/1.0.0/schema.json", "version": "1.0",
        "artifacts": [{"report": {"path": f"{NAME}.Report"}}], "settings": {"enableAutoRecovery": True}})
    write(model_dir / "definition.pbism", {"version": "1.0", "settings": {}})
    write(model_dir / "model.bim", model())
    write(report_dir / "definition.pbir", {"version": "4.0", "datasetReference": {
        "byPath": {"path": f"../{NAME}.SemanticModel"}}})
    definition = report_dir / "definition"
    item = f"{SCHEMA}/item/report/definition"
    write(definition / "version.json", {"$schema": f"{item}/versionMetadata/1.0.0/schema.json", "version": "2.0.0"})
    write(definition / "report.json", {
        "$schema": f"{item}/report/1.2.0/schema.json",
        "themeCollection": {"baseTheme": {"name": "CY24SU10", "reportVersionAtImport": "5.61",
                                          "type": "SharedResources"}},
        "layoutOptimization": "None"})
    order = []
    for key, display, visuals in pages():
        order.append(key)
        folder = definition / "pages" / key
        write(folder / "page.json", {"$schema": f"{item}/page/2.0.0/schema.json", "name": key,
                                     "displayName": display, "displayOption": "FitToPage",
                                     "height": 720, "width": 1280})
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
