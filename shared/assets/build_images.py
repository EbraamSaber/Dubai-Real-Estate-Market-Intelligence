"""Download the approved Wikimedia Commons photographs, resize them and record their attribution.

Usage: python shared/assets/build_images.py            photographs listed in selection.json
       python shared/assets/build_images.py --screens  copy dashboard screenshots for the slides

Only openly licensed files are accepted. Where a photograph carries camera coordinates they are
compared with the area shape; the result is stored in images.json.
"""
from __future__ import annotations

import html
import io
import json
import re
import sys
import time
import urllib.parse
import urllib.request
from pathlib import Path

from PIL import Image
from shapely.geometry import Point, shape

ASSETS = Path(__file__).resolve().parent
ROOT = ASSETS.parents[1]
API = "https://commons.wikimedia.org/w/api.php?"
AGENT = {"User-Agent": "research-client/1.0"}
ALLOWED = ("cc by", "cc0", "public domain")
WIDTH, MAX_HEIGHT, QUALITY = 1600, 1000, 78


def get(url: str) -> bytes:
    for attempt in range(1, 6):
        try:
            with urllib.request.urlopen(urllib.request.Request(url, headers=AGENT), timeout=90) as response:
                return response.read()
        except OSError:
            if attempt == 5:
                raise
            time.sleep(10 * attempt)
    raise AssertionError("unreachable")


def details(title: str) -> dict:
    query = {"action": "query", "format": "json", "titles": title, "prop": "imageinfo|coordinates",
             "iiprop": "url|extmetadata", "iiurlwidth": WIDTH, "coprimary": "all"}
    page = next(iter(json.loads(get(API + urllib.parse.urlencode(query)))["query"]["pages"].values()))
    return page | {"info": page["imageinfo"][0]}


def plain(value: str) -> str:
    return " ".join(html.unescape(re.sub(r"<[^>]+>", " ", value)).split())


def author(name: str) -> str:
    profile = re.fullmatch(r"https?://pixabay\.com/users/(.+?)(?:-\d+)?/?", name)
    return f"{profile.group(1)} (Pixabay)" if profile else name or "Unknown"


def area_shapes() -> dict:
    path = ROOT / "shared" / "geography" / "areas.geojson"
    return {f["properties"]["area_key"]: shape(f["geometry"]) for f in json.loads(path.read_text(encoding="utf-8"))["features"]}


def verify(lat, lon, keys: list[str], shapes: dict) -> str:
    if not keys:
        return "City view; identified by its Wikimedia Commons title and category"
    if lat is None:
        return "No camera coordinates; identified by its Wikimedia Commons title and category"
    distances = [shapes[k].distance(Point(lon, lat)) * 106 for k in keys if k in shapes]  # degrees to km
    if not distances:
        return "Camera coordinates present; area has no shape to compare with"
    km = min(distances)
    return "Camera position is inside the area" if km == 0 else f"Camera position is {km:.1f} km from the area shape"


def photographs() -> None:
    selection = json.loads((ASSETS / "selection.json").read_text(encoding="utf-8"))
    shapes = area_shapes()
    target = ASSETS / "images"
    target.mkdir(exist_ok=True)
    out = []
    for item in selection:
        page = details(item["title"])
        info, meta = page["info"], page["info"]["extmetadata"]
        value = lambda key: plain(meta.get(key, {}).get("value", ""))
        licence = value("LicenseShortName")
        if not licence.lower().startswith(ALLOWED) or "nc" in licence.lower().split("-") or "nd" in licence.lower().split("-"):
            raise SystemExit(f"{item['title']}: licence not allowed: {licence}")
        picture = Image.open(io.BytesIO(get(info.get("thumburl") or info["url"]))).convert("RGB")
        picture.thumbnail((WIDTH, WIDTH))
        if picture.height > MAX_HEIGHT:  # centre crop tall pictures to a landscape frame
            top = (picture.height - MAX_HEIGHT) // 2
            picture = picture.crop((0, top, picture.width, top + MAX_HEIGHT))
        file = f"{item['id']}.jpg"
        picture.save(target / file, "JPEG", quality=QUALITY, optimize=True, progressive=True)
        coordinates = page.get("coordinates", [{}])[0]
        lat, lon = coordinates.get("lat"), coordinates.get("lon")
        out.append({
            "id": item["id"], "file": file, "subject": item["subject"], "areaKeys": item["areaKeys"], "title": item["title"],
            "artist": author(value("Artist")), "licence": licence, "licenceUrl": meta.get("LicenseUrl", {}).get("value", ""),
            "source": info["descriptionurl"], "taken": value("DateTimeOriginal")[:10], "lat": lat, "lon": lon,
            "verification": verify(lat, lon, item["areaKeys"], shapes),
        })
        print(f"{file}: {picture.size} {licence} | {out[-1]['verification']}", flush=True)
        time.sleep(2)
    (ASSETS / "images.json").write_text(json.dumps(out, ensure_ascii=False, indent=1), encoding="utf-8")


def screens() -> None:
    target = ASSETS / "screens"
    target.mkdir(exist_ok=True)
    for name in ("overview", "explorer", "investment", "compare"):
        source = ROOT / "visuals" / "dashboard" / f"desktop_{name}.png"
        if not source.exists():
            continue
        picture = Image.open(source).convert("RGB")
        picture = picture.crop((0, 0, picture.width, min(900, picture.height)))
        picture.thumbnail((1100, 1100))
        picture.save(target / f"{name}.jpg", "JPEG", quality=80, optimize=True)
        print(f"screens/{name}.jpg {picture.size}")


if __name__ == "__main__":
    screens() if "--screens" in sys.argv else photographs()
