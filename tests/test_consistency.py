"""Recompute key figures from the raw and interim files in pandas and compare with SQL and the web files."""
import json

import pandas as pd
import pytest

from conftest import ROOT

WEB = ROOT / "shared" / "data"
SHAPES = ROOT / "shared" / "geography" / "areas.geojson"


@pytest.fixture(scope="module")
def raw_sales(db):
    """Independent pandas version of the residential sale rules, last 12 complete months."""
    path = sorted((ROOT / "data" / "raw" / "sales_hf").glob("*/dld_sales_transactions.parquet"))[-1]
    s = pd.read_parquet(path, columns=["instance_date", "usage_label", "property_type_label",
                                       "property_sub_type", "price_aed", "quality_flags"])
    s = s[(pd.to_datetime(s.instance_date) >= "2025-12-01") & (pd.to_datetime(s.instance_date) < "2026-12-01")]
    home = (s.usage_label == "Residential") & (
        ((s.property_type_label == "Unit") & s.property_sub_type.isin(["Flat", "Stacked Townhouses"]))
        | ((s.property_type_label == "Villa") & (s.property_sub_type.isna() | (s.property_sub_type == "Villa")))
        | ((s.property_type_label == "Building") & (s.property_sub_type == "Villa")))
    return s[home]


@pytest.fixture(scope="module")
def raw_rents(db):
    months = pd.period_range("2025-12", "2026-11", freq="M").astype(str)
    r = pd.concat(pd.read_parquet(ROOT / "data" / "interim" / "rent_monthly" / f"{m}.parquet") for m in months)
    return r[(r.usage == "Residential") & r.ptype.isin(["Flat", "Studio", "Villa"]) & (r.units == 1)]


@pytest.fixture(scope="module")
def headline(db):
    return json.loads((WEB / "headline.json").read_text(encoding="utf-8"))["All"]["now"]


def test_sales_count_value_and_median_agree(raw_sales, headline):
    priced = raw_sales[(raw_sales.quality_flags & 25) == 0]
    assert headline["sales"] == len(raw_sales)
    assert headline["value"] == pytest.approx(float(priced.price_aed.sum()))
    assert headline["medianPrice"] == pytest.approx(float(priced.price_aed.median()))


def test_rent_count_and_median_agree(raw_rents, headline):
    valid = raw_rents[raw_rents.annual_aed.between(10_000, 3_000_000)]
    assert headline["contracts"] == len(raw_rents)
    assert headline["medianRent"] == pytest.approx(float(valid.annual_aed.median()))


def test_yield_recomputes_from_fact_tables(db):
    sales = db.execute("""SELECT area_key, home_type, bedrooms, coalesce(band,'any') AS band, price_aed
        FROM fact_sale WHERE price_ok AND reg_type='Ready' AND bedrooms IS NOT NULL
        AND (home_type='Villa' OR band IS NOT NULL) AND month >= DATE '2025-12-01' AND month <= DATE '2026-11-01'""").df()
    rents = db.execute("""SELECT area_key, home_type, bedrooms, coalesce(band,'any') AS band, annual_aed
        FROM fact_rent WHERE rent_ok AND bedrooms IS NOT NULL AND (home_type='Villa' OR band IS NOT NULL)
        AND month >= DATE '2025-12-01' AND month <= DATE '2026-11-01'""").df()
    keys = ["area_key", "home_type", "bedrooms", "band"]
    s = sales.groupby(keys).price_aed.agg(["median", "size"])
    r = rents.groupby(keys).annual_aed.agg(["median", "size"])
    both = s.join(r, how="inner", suffixes=("_s", "_r"))
    both = both[(both.size_s >= 30) & (both.size_r >= 30)]
    both["weighted"] = 100 * both.median_r / both.median_s * both.size_s
    totals = both.groupby(["area_key", "home_type"])[["weighted", "size_s"]].sum()
    expected = totals.weighted / totals.size_s
    actual = db.execute("SELECT * FROM yield_area").df().set_index(["area_key", "home_type"]).gross_yield_pct
    assert len(actual) == len(expected) > 20
    pd.testing.assert_series_equal(actual.sort_index(), expected.sort_index(), check_names=False, rtol=1e-9)


def test_only_residential_home_types_reach_the_facts(db):
    for table in ("fact_sale", "fact_rent"):
        types = {row[0] for row in db.execute(f"SELECT DISTINCT home_type FROM {table}").fetchall()}
        assert types == {"Apartment", "Villa"}


def test_web_files_match_the_database_and_hold_no_records(db):
    areas = json.loads((WEB / "areas.json").read_text(encoding="utf-8"))
    for area in areas[:25]:
        sales = db.execute("SELECT sales FROM area_kpi WHERE area_key=? AND home_type=?",
                           [area["area_key"], area["home_type"]]).fetchall()[0][0]
        assert area["sales"] == sales
    text = "".join(p.read_text(encoding="utf-8") for p in WEB.glob("*.json"))
    assert "transaction_id" not in text


def test_map_shapes_only_use_known_areas(db):
    shapes = json.loads(SHAPES.read_text(encoding="utf-8"))
    known = {row[0] for row in db.execute("SELECT area_key FROM dim_area").fetchall()}
    keys = [f["properties"]["area_key"] for f in shapes["features"]]
    assert keys and len(keys) == len(set(keys)) and set(keys) <= known


def test_map_classes_never_present_a_point_as_a_boundary():
    for feature in json.loads(SHAPES.read_text(encoding="utf-8"))["features"]:
        kind, geometry = feature["properties"]["kind"], feature["geometry"]["type"]
        assert kind in ("boundary", "outline", "point")
        assert (geometry == "Point") == (kind == "point")


def test_map_coverage_counts_add_up(db):
    meta = json.loads((WEB / "meta.json").read_text(encoding="utf-8"))
    unmapped = json.loads((WEB / "unmapped.json").read_text(encoding="utf-8"))
    counts = meta["map"]
    assert counts["boundary"] + counts["outline"] + counts["point"] + counts["unmapped"] == meta["areas"]
    assert len(unmapped) == counts["unmapped"]


def test_boundaries_lie_inside_dubai():
    for feature in json.loads(SHAPES.read_text(encoding="utf-8"))["features"]:
        stack = [feature["geometry"]["coordinates"]]
        while stack:
            item = stack.pop()
            if isinstance(item[0], (int, float)):
                assert 54.5 < item[0] < 56.3 and 24.5 < item[1] < 25.6, feature["properties"]["label"]
            else:
                stack.extend(item)
