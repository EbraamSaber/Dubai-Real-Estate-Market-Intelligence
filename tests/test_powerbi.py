"""Static checks on the generated Power BI project.

They show that the files agree with each other. They do not replace opening the report in
Power BI Desktop: DAX is not executed and nothing is drawn.
"""
import importlib.util
import json
import re
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
REPORT = ROOT / "power_bi" / "Dubai_Real_Estate.Report"
SEMANTIC = ROOT / "power_bi" / "Dubai_Real_Estate.SemanticModel"
TMDL = SEMANTIC / "definition"  # written by Power BI Desktop when it saves; model.bim before that


def read(path: Path):
    return json.loads(path.read_text(encoding="utf-8"))


@pytest.fixture(scope="module")
def model():
    """The model the generator defines. test_saved_model_matches_the_generator ties it to the files."""
    spec = importlib.util.spec_from_file_location("build_pbip", ROOT / "power_bi" / "build_pbip.py")
    builder = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(builder)
    return builder.model()["model"]


@pytest.fixture(scope="module")
def tables(model):
    return {t["name"]: t for t in model["tables"]}


def unquote(name: str) -> str:
    return name[1:-1].replace("''", "'") if name.startswith("'") else name


def saved_shape():
    """(tables, columns, measures, relationships) as the project holds them on disk."""
    if not TMDL.is_dir():
        model = read(SEMANTIC / "model.bim")["model"]
        return ({t["name"] for t in model["tables"]},
                {(t["name"], c["name"]) for t in model["tables"] for c in t["columns"]},
                {(t["name"], m["name"]) for t in model["tables"] for m in t.get("measures", [])},
                {(r["fromTable"], r["fromColumn"], r["toTable"], r["toColumn"]) for r in model["relationships"]})
    name = r"('(?:[^']|'')+'|[^\s=.]+)"
    names, columns, measures = set(), set(), set()
    for path in (TMDL / "tables").glob("*.tmdl"):
        text = path.read_text(encoding="utf-8-sig")
        table = unquote(re.search(rf"^table {name}", text, re.M).group(1))
        names.add(table)
        columns |= {(table, unquote(n)) for n in re.findall(rf"^\tcolumn {name}", text, re.M)}
        measures |= {(table, unquote(n)) for n in re.findall(rf"^\tmeasure {name}", text, re.M)}
    links = set()
    for block in re.split(r"^relationship ", (TMDL / "relationships.tmdl").read_text(encoding="utf-8-sig"), flags=re.M)[1:]:
        ends = [re.search(rf"{side}Column: {name}\.{name}", block).groups() for side in ("from", "to")]
        links.add(tuple(unquote(part) for end in ends for part in end))
    return names, columns, measures, links


def test_saved_model_matches_the_generator(model):
    names, columns, measures, links = saved_shape()
    assert names == {t["name"] for t in model["tables"]}
    assert columns == {(t["name"], c["name"]) for t in model["tables"] for c in t["columns"]}
    assert measures == {(t["name"], m["name"]) for t in model["tables"] for m in t.get("measures", [])}
    assert links == {(r["fromTable"], r["fromColumn"], r["toTable"], r["toColumn"]) for r in model["relationships"]}


def test_model_is_stored_once():
    assert TMDL.is_dir() != (SEMANTIC / "model.bim").is_file()


def references(node):
    """Every (kind, table, name) a visual asks the model for."""
    if isinstance(node, dict):
        for kind in ("Column", "Measure"):
            entry = node.get(kind)
            if isinstance(entry, dict) and "Property" in entry:
                entity = entry["Expression"]["SourceRef"].get("Entity")
                if entity:
                    yield kind, entity, entry["Property"]
        for value in node.values():
            yield from references(value)
    elif isinstance(node, list):
        for value in node:
            yield from references(value)


def test_visuals_only_use_fields_in_the_model(tables):
    missing = []
    for path in REPORT.glob("definition/pages/*/visuals/*/visual.json"):
        for kind, table, name in references(read(path)):
            key = "columns" if kind == "Column" else "measures"
            if name not in {item["name"] for item in tables.get(table, {}).get(key, [])}:
                missing.append(f"{path.parent.name}: {table}[{name}]")
    assert not missing


def test_names_do_not_collide(tables):
    """Power BI compares names without regard to case and refuses to load a model that repeats one."""
    clashes, measure_names = [], {}
    for name, table in tables.items():
        columns = [c["name"].lower() for c in table["columns"]]
        clashes += [f"{name}: column {c} twice" for c in set(columns) if columns.count(c) > 1]
        for measure in table.get("measures", []):
            key = measure["name"].lower()
            if key in columns:
                clashes.append(f"{name}: measure {measure['name']} has the name of a column")
            if key in measure_names:
                clashes.append(f"{name}: measure {measure['name']} also in {measure_names[key]}")
            measure_names[key] = name
    assert not clashes


def test_variables_are_not_dax_function_names(tables):
    """A variable named like a function (Now, Today, ...) is a syntax error that only appears at query time."""
    reserved = {"now", "today", "date", "year", "month", "day", "time", "value", "values", "sum", "min", "max", "rank", "filter"}
    bad = [f"{measure['name']}: VAR {name}" for table in tables.values() for measure in table.get("measures", [])
           for name in re.findall(r"\bVAR\s+([@\w]+)", "\n".join(measure["expression"])) if name.lower() in reserved]
    assert not bad


def test_relationships_join_existing_columns(model, tables):
    for link in model["relationships"]:
        for side in ("from", "to"):
            columns = {c["name"] for c in tables[link[f"{side}Table"]]["columns"]}
            assert link[f"{side}Column"] in columns, link["name"]


def test_visuals_fit_on_their_page():
    for path in REPORT.glob("definition/pages/*/visuals/*/visual.json"):
        box = read(path)["position"]
        assert box["x"] >= 0 and box["y"] >= 0, path.parent.name
        assert box["x"] + box["width"] <= 1280 and box["y"] + box["height"] <= 720, path.parent.name


def test_forecast_chart_opens_on_one_series():
    """Unfiltered, the chart would average annual rents together with prices per square foot."""
    selected = {}
    for path in REPORT.glob("definition/pages/forecast/visuals/*/visual.json"):
        body = read(path)["visual"]
        if body["visualType"] != "slicer":
            continue
        own = body["query"]["queryState"]["Values"]["projections"][0]["field"]["Column"]["Property"]
        where = body["objects"]["general"][0]["properties"]["filter"]["filter"]["Where"][0]["Condition"]["In"]
        assert where["Expressions"][0]["Column"]["Property"] == own, "a slicer must filter its own field"
        selected[own] = where["Values"][0][0]["Literal"]["Value"]
    assert selected == {"metric": "'Annual rent'", "series": "'Dubai apartments'"}


def test_registered_resources_exist():
    package = read(REPORT / "definition" / "report.json")["resourcePackages"][0]
    for item in package["items"]:
        assert (REPORT / "StaticResources" / "RegisteredResources" / item["path"]).is_file(), item["path"]


def test_map_holds_every_shape_and_no_points():
    shared = read(ROOT / "shared" / "geography" / "areas.geojson")["features"]
    shapes = {f["properties"]["label"] for f in shared if f["properties"]["kind"] != "point"}
    drawn = read(REPORT / "StaticResources" / "RegisteredResources" / "dubai_areas.json")["features"]
    assert {f["properties"]["name"] for f in drawn} == shapes
    assert all(f["geometry"]["type"] in ("Polygon", "MultiPolygon") for f in drawn)
