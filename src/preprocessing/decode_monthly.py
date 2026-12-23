"""Decode the monthly dictionary-coded files into one Parquet file per month.

Each file carries its own dictionary, so codes are only meaningful inside that file.
Raw files are read, never changed.
"""
from __future__ import annotations

import gzip
import json
from pathlib import Path

import pyarrow as pa
import pyarrow.parquet as pq

ROOT = Path(__file__).resolve().parents[2]
RAW = ROOT / "data" / "raw"
INTERIM = ROOT / "data" / "interim"

# column -> key of its lookup list inside the file's "dict"
RENT_CODES = {"project": "p", "area": "a", "community": "c", "rooms": "r",
              "ptype": "k", "usage": "u"}
SALES_CODES = {"project": "p", "building": "b", "area": "a", "community": "c", "rooms": "r",
               "subtype": "s", "ptype": "k", "usage": "u", "metro": "m"}

TEXT, NUMBER, INTEGER = pa.string(), pa.float64(), pa.int64()
RENT_TYPES = {"day": INTEGER, "months": NUMBER, "project": TEXT, "project_number": TEXT,
              "area": TEXT, "community": TEXT, "rooms": TEXT, "ptype": TEXT, "usage": TEXT,
              "sqft": NUMBER, "annual_aed": NUMBER, "renewal": INTEGER, "units": INTEGER}
SALES_TYPES = {"day": INTEGER, "type": TEXT, "project": TEXT, "project_number": TEXT,
               "building": TEXT, "area": TEXT, "community": TEXT, "rooms": TEXT,
               "subtype": TEXT, "ptype": TEXT, "usage": TEXT, "offplan": INTEGER,
               "sqft": NUMBER, "amount_aed": NUMBER, "aed_sqft": NUMBER,
               "parking": INTEGER, "metro": TEXT}


def read_payload(path: Path) -> dict:
    content = path.read_bytes()
    return json.loads(gzip.decompress(content) if content[:2] == b"\x1f\x8b" else content)


def decode(payload: dict, codes: dict, types: dict) -> pa.Table:
    """Turn coded rows into a typed table with a month column."""
    columns = payload["cols"]
    unexpected = set(columns) ^ set(types)
    if unexpected:
        raise ValueError(f"{payload['month']}: column set changed: {sorted(unexpected)}")
    values = list(zip(*payload["rows"])) if payload["rows"] else [[] for _ in columns]
    arrays = {"month": pa.array([payload["month"]] * len(payload["rows"]), TEXT)}
    for name, column in zip(columns, values):
        if name in codes:
            lookup = payload["dict"][codes[name]]
            column = [None if i is None or i < 0 else lookup[i] for i in column]
        if types[name] == TEXT:
            column = [None if v in (None, "", -1) else str(v) for v in column]
        arrays[name] = pa.array(column, types[name])
    return pa.table(arrays)


def main() -> None:
    for folder, codes, types in (("rent_monthly", RENT_CODES, RENT_TYPES),
                                 ("sales_monthly", SALES_CODES, SALES_TYPES)):
        retrievals = sorted(p for p in (RAW / folder).iterdir() if p.is_dir())
        out = INTERIM / folder
        out.mkdir(parents=True, exist_ok=True)
        total = 0
        for path in sorted(retrievals[-1].glob("*.json.gz")):
            payload = read_payload(path)
            table = decode(payload, codes, types)
            pq.write_table(table, out / f"{payload['month']}.parquet")
            total += table.num_rows
        print(f"{folder}: {total:,} rows decoded from {retrievals[-1].name}")


if __name__ == "__main__":
    main()
