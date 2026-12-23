"""Match DLD areas to OpenStreetMap community boundaries by name and write a GeoJSON file.

Boundaries are used exactly as mapped in OpenStreetMap (ODbL). Unmatched areas are left off
the map and counted; no shape or coordinate is ever invented.
"""
from __future__ import annotations

import json
import re
from pathlib import Path

import duckdb
import geopandas as gpd
import pandas as pd
from shapely.geometry import LineString
from shapely.ops import polygonize, unary_union

ROOT = Path(__file__).resolve().parents[2]
DATABASE = ROOT / "data" / "processed" / "dubai.duckdb"
OUTPUT = ROOT / "data" / "processed" / "areas.geojson"

ORDINALS = {"first": "1", "second": "2", "third": "3", "fourth": "4", "fifth": "5",
            "sixth": "6", "seventh": "7", "eighth": "8"}


def normalise(name: str) -> str:
    """Spelling-only normalisation: case, punctuation, 'First' = '1', optional leading 'Al'."""
    words = re.sub(r"[^a-z0-9 ]", " ", name.lower().replace("'", "")).split()
    words = [ORDINALS.get(w, w) for w in words if w not in ("al", "the")]
    return "".join(words).replace("barshaa", "barsha").replace("thanayah", "thanyah")


def to_polygon(element: dict):
    """Build a (multi)polygon from an Overpass way or relation."""
    if element["type"] == "way":
        lines = [element.get("geometry", [])]
    else:
        lines = [m.get("geometry", []) for m in element.get("members", [])
                 if m.get("type") == "way" and m.get("role") != "inner"]
    segments = [LineString([(p["lon"], p["lat"]) for p in line]) for line in lines if len(line) > 1]
    if not segments:
        return None
    shapes = list(polygonize(unary_union(segments)))
    return unary_union(shapes) if shapes else None


def read_boundaries() -> dict:
    path = sorted((ROOT / "data" / "raw" / "osm").glob("*/dubai_communities_overpass.json"))[-1]
    shapes: dict = {}
    for element in json.loads(path.read_text(encoding="utf-8"))["elements"]:
        tags = element.get("tags", {})
        names = [tags.get(k) for k in ("name:en", "alt_name:en", "official_name:en", "name", "alt_name")]
        polygon = to_polygon(element)
        if polygon is None or polygon.is_empty:
            continue
        for name in filter(None, names):
            key = normalise(name)
            # keep the largest shape when several share a name
            if key and (key not in shapes or polygon.area > shapes[key][0].area):
                shapes[key] = (polygon, tags.get("name:en") or name, f"{element['type']}/{element['id']}")
    return shapes


def run(database: Path = DATABASE):
    shapes = read_boundaries()
    with duckdb.connect(str(database)) as con:
        areas = con.execute("""SELECT d.area_key, d.area_name, d.community, d.community_share, d.label,
                                 coalesce(sum(k.sales), 0) AS sales
                               FROM dim_area d LEFT JOIN area_kpi k USING (area_key)
                               GROUP BY ALL""").df()
        rows, used = [], set()
        # busiest areas first, so a shared community name goes to the area with most sales
        for area in areas.sort_values("sales", ascending=False).itertuples():
            candidates = [("DLD area name", area.area_name)]
            if isinstance(area.community, str) and area.community_share >= 0.6:
                candidates.append(("community name", area.community))
            for method, name in candidates:
                key = normalise(name)
                if key in shapes and shapes[key][2] not in used:
                    polygon, osm_name, osm_id = shapes[key]
                    used.add(osm_id)
                    rows.append({"area_key": area.area_key, "label": area.label, "matched_by": method,
                                 "osm_name": osm_name, "osm_id": osm_id, "geometry": polygon})
                    break
        matched = gpd.GeoDataFrame(rows, geometry="geometry", crs="EPSG:4326")
        matched["geometry"] = matched.geometry.simplify(0.0002, preserve_topology=True)
        OUTPUT.write_text(matched.to_json(drop_id=True), encoding="utf-8")
        table = pd.DataFrame(matched.drop(columns="geometry"))
        con.register("frame", table)
        con.execute("CREATE OR REPLACE TABLE geo_match AS SELECT * FROM frame")
    share = areas[areas.area_key.isin(table.area_key)].sales.sum() / areas.sales.sum()
    return table, len(areas), float(share)


if __name__ == "__main__":
    table, total, share = run()
    print(f"matched {len(table)} of {total} areas, covering {share:.1%} of last-12-month sales")
    print(table.matched_by.value_counts().to_string())
