"""Match DLD areas to OpenStreetMap geography by name and write a GeoJSON file.

Three classes, recorded on every feature and never mixed up:
  boundary  - administrative or place boundary mapped in OpenStreetMap
  outline   - named residential footprint; the DLD area may extend beyond it
  point     - a place point; a location only, not a boundary
Shapes are used as mapped in OpenStreetMap (ODbL). Unmatched areas are left off the map and
counted; no shape or coordinate is ever invented.
"""
from __future__ import annotations

import json
import re
from pathlib import Path

import duckdb
import geopandas as gpd
import pandas as pd
from shapely.geometry import LineString, Point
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


KM2_PER_SQUARE_DEGREE = 12_300 * 0.906  # near 25 degrees north
MIN_OUTLINE_KM2 = 0.2                     # smaller footprints are single compounds, not communities


def elements(name: str) -> list[dict]:
    path = sorted((ROOT / "data" / "raw" / "osm").glob(f"*/{name}"))[-1]
    return json.loads(path.read_text(encoding="utf-8"))["elements"]


def index(items: list[dict], kind: str) -> dict:
    """name key -> (geometry, OSM name, OSM id)."""
    found: dict = {}
    for element in items:
        tags = element.get("tags", {})
        if kind == "point":
            if element["type"] != "node":
                continue
            geometry = Point(element["lon"], element["lat"])
        else:
            if element["type"] == "node":
                continue
            geometry = to_polygon(element)
            if geometry is None or geometry.is_empty:
                continue
            if kind == "outline" and geometry.area * KM2_PER_SQUARE_DEGREE < MIN_OUTLINE_KM2:
                continue
        for name in filter(None, (tags.get(k) for k in ("name:en", "alt_name:en", "official_name:en", "name", "alt_name"))):
            keys = [normalise(name)]
            if kind != "boundary" and keys[0].endswith("dubai"):
                keys.append(keys[0][: -len("dubai")])
            for key in filter(None, keys):
                # keep the largest shape when several share a name
                if key not in found or geometry.area > found[key][0].area:
                    found[key] = (geometry, tags.get("name:en") or name, f"{element['type']}/{element['id']}")
    return found


def layers() -> list[tuple[str, dict]]:
    """In order of preference."""
    outlines = elements("dubai_outlines_overpass.json")
    return [("boundary", index(elements("dubai_communities_overpass.json"), "boundary")),
            ("outline", index(outlines, "outline")),
            ("point", index(outlines + elements("dubai_communities_overpass.json"), "point"))]


def run(database: Path = DATABASE):
    available = layers()
    with duckdb.connect(str(database)) as con:
        areas = con.execute("""SELECT d.area_key, d.area_name, d.community, d.community_share, d.label,
                                 coalesce(sum(k.sales), 0) AS sales
                               FROM dim_area d LEFT JOIN area_kpi k USING (area_key)
                               GROUP BY ALL""").df()
        rows, used = [], set()
        ordered = list(areas.sort_values(["sales", "area_key"], ascending=[False, True]).itertuples())
        matched_keys: set = set()
        # every area gets a chance at a better class before any area takes a weaker one
        for kind, shapes in available:
            # busiest areas first, so a shared community name goes to the area with most sales
            for area in ordered:
                if area.area_key in matched_keys:
                    continue
                candidates = [("DLD area name", area.area_name)]
                if isinstance(area.community, str) and area.community_share >= 0.6:
                    candidates.append(("community name", area.community))
                for method, name in candidates:
                    key = normalise(name)
                    if key in shapes and shapes[key][2] not in used:
                        geometry, osm_name, osm_id = shapes[key]
                        used.add(osm_id)
                        matched_keys.add(area.area_key)
                        rows.append({"area_key": area.area_key, "label": area.label, "kind": kind,
                                     "matched_by": method, "osm_name": osm_name, "osm_id": osm_id,
                                     "geometry": geometry})
                        break
        matched = gpd.GeoDataFrame(rows, geometry="geometry", crs="EPSG:4326")
        matched["geometry"] = matched.geometry.simplify(0.0002, preserve_topology=True)
        OUTPUT.write_text(matched.to_json(drop_id=True), encoding="utf-8")
        table = pd.DataFrame(matched.drop(columns="geometry"))
        con.register("frame", table)
        con.execute("CREATE OR REPLACE TABLE geo_match AS SELECT * FROM frame")
    shaped = table[table.kind != "point"].area_key
    share = areas[areas.area_key.isin(shaped)].sales.sum() / areas.sales.sum()
    return table, len(areas), float(share)


if __name__ == "__main__":
    table, total, share = run()
    print(f"matched {len(table)} of {total} areas; boundaries and outlines cover {share:.1%} of last-12-month sales")
    print(table.groupby(["kind", "matched_by"]).size().to_string())
