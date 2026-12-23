"""Download raw source files and record a manifest.

Raw files are written once and never overwritten. Run:
    python src/data_ingestion/download.py [--date YYYY-MM-DD]
"""
from __future__ import annotations

import argparse
import datetime as dt
import gzip
import hashlib
import json
import logging
import time
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
RAW = ROOT / "data" / "raw"
AGENT = "research-client/1.0"
PAUSE_SECONDS = 0.6

HF = "https://huggingface.co/datasets"
SALES_REPO = f"{HF}/dubairealestatedata/dubai-real-estate-sales-transactions/resolve/main"
AGG_REPO = f"{HF}/datadubai/dubai-real-estate-dld/resolve/main"
AGG_FILES = [
    "areas", "communities", "community_bedrooms", "community_monthly",
    "community_yearly", "developers", "market_bedrooms", "market_monthly",
    "market_yearly", "projects", "rents_by_community", "yields_by_community",
]
OVERPASS = "https://overpass-api.de/api/interpreter"
OSM_QUERY = """[out:json][timeout:180];
area["ISO3166-2"="AE-DU"]["admin_level"="4"]->.d;
(relation(area.d)["boundary"="administrative"]["admin_level"~"^(9|10|11)$"];
 way(area.d)["boundary"="administrative"]["admin_level"~"^(9|10|11)$"];
 relation(area.d)["place"~"suburb|neighbourhood|quarter"];
 way(area.d)["place"~"suburb|neighbourhood|quarter"];);
out geom;"""
# Named residential outlines and place points, used only where no administrative boundary matches.
OSM_OUTLINE_QUERY = """[out:json][timeout:180];
area["ISO3166-2"="AE-DU"]["admin_level"="4"]->.d;
(way(area.d)["landuse"="residential"]["name"];
 relation(area.d)["landuse"="residential"]["name"];
 node(area.d)["place"~"suburb|neighbourhood|quarter"];);
out geom;"""


def month_range(first: str, last: str):
    year, month = map(int, first.split("-"))
    while f"{year}-{month:02d}" <= last:
        yield f"{year}-{month:02d}"
        year, month = (year + 1, 1) if month == 12 else (year, month + 1)


def sources(today: dt.date):
    """Yield (source_id, file name, url, licence, post body)."""
    odl = "Dubai Open Data Licence (DLD records)"
    for name in ["dld_sales_transactions.parquet", "LICENSE.md", "README.md",
                 "DATA_DICTIONARY.md", "export-manifest.json"]:
        yield "sales_hf", name, f"{SALES_REPO}/{name}", odl, None
    for kind, folder in (("t", "sales_monthly"), ("r", "rent_monthly")):
        for month in month_range("2010-01", f"{today:%Y-%m}"):
            yield (folder, f"{month}.json.gz",
                   f"https://datadubai.ae/data/dld/m/{kind}/{month}.json.gz",
                   "CC BY 4.0 as stated by publisher; DLD records", None)
    for name in AGG_FILES:
        yield "aggregates_hf", f"{name}.csv", f"{AGG_REPO}/data/{name}.csv", "CC BY 4.0", None
    yield "aggregates_hf", "README.md", f"{AGG_REPO}/README.md", "CC BY 4.0", None
    yield ("osm", "dubai_communities_overpass.json", OVERPASS, "ODbL",
           urllib.parse.urlencode({"data": OSM_QUERY}).encode())
    yield ("osm", "dubai_outlines_overpass.json", OVERPASS, "ODbL",
           urllib.parse.urlencode({"data": OSM_OUTLINE_QUERY}).encode())
    yield ("dld_report", "dld_annual_review_2025.pdf",
           "https://dubailand.gov.ae/media/gpzjz0se/dubai-real-estate-market-annual-data-review-2025-english.pdf",
           "DLD website terms (benchmark reference only)", None)


def fetch(url: str, body: bytes | None) -> bytes:
    request = urllib.request.Request(url, data=body, headers={"User-Agent": AGENT})
    for attempt in range(1, 4):
        try:
            with urllib.request.urlopen(request, timeout=300) as response:
                return response.read()
        except urllib.error.HTTPError as error:
            if error.code in (401, 403, 404):  # not retried: access is not allowed or file absent
                raise
            logging.warning("HTTP %s on attempt %s: %s", error.code, attempt, url)
        except (urllib.error.URLError, TimeoutError, ConnectionError) as error:
            logging.warning("%s on attempt %s: %s", error, attempt, url)
        time.sleep(5 * attempt)
    raise RuntimeError(f"Failed after 3 attempts: {url}")


def validate(name: str, content: bytes) -> None:
    """Reject files that are not what their name says (for example an error page)."""
    if not content:
        raise ValueError(f"{name}: empty response")
    if name.endswith(".parquet") and content[:4] != b"PAR1":
        raise ValueError(f"{name}: not a Parquet file")
    if name.endswith(".pdf") and content[:4] != b"%PDF":
        raise ValueError(f"{name}: not a PDF")
    if name.endswith(".json.gz"):
        payload = json.loads(gzip.decompress(content) if content[:2] == b"\x1f\x8b" else content)
        if not {"cols", "rows", "dict"} <= payload.keys():
            raise ValueError(f"{name}: unexpected structure")
        if payload["n"] != len(payload["rows"]):
            raise ValueError(f"{name}: row count does not match header")


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--date", default=dt.date.today().isoformat())
    args = parser.parse_args()
    today = dt.date.fromisoformat(args.date)

    (ROOT / "logs").mkdir(exist_ok=True)
    logging.basicConfig(
        level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s",
        handlers=[logging.StreamHandler(), logging.FileHandler(ROOT / "logs" / "download.log")])

    manifest_path = RAW / f"manifest_{today}.json"
    manifest = json.loads(manifest_path.read_text()) if manifest_path.exists() else {}
    failures = []
    for source, name, url, licence, body in sources(today):
        target = RAW / source / str(today) / name
        key = target.relative_to(RAW).as_posix()
        if target.exists() and key in manifest:
            continue
        try:
            content = fetch(url, body)
            validate(name, content)
        except Exception as error:  # record and continue; reported at the end
            logging.error("%s: %s", key, error)
            failures.append(key)
            continue
        target.parent.mkdir(parents=True, exist_ok=True)
        temporary = target.with_suffix(target.suffix + ".tmp")
        temporary.write_bytes(content)
        temporary.replace(target)
        manifest[key] = {
            "url": url, "licence": licence, "bytes": len(content),
            "sha256": hashlib.sha256(content).hexdigest(),
            "retrieved_at": dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds"),
        }
        manifest_path.write_text(json.dumps(manifest, indent=1))
        logging.info("saved %s (%s bytes)", key, len(content))
        time.sleep(PAUSE_SECONDS)
    logging.info("done: %s files in manifest, %s failures %s", len(manifest), len(failures), failures)
    return 1 if failures else 0


if __name__ == "__main__":
    raise SystemExit(main())
