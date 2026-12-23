"""Rebuild the DuckDB database from raw and interim files by running the SQL layers in order."""
from __future__ import annotations

import os
from pathlib import Path

import duckdb

ROOT = Path(__file__).resolve().parents[2]
DATABASE = ROOT / "data" / "processed" / "dubai.duckdb"
SCRIPTS = ["schema", "staging", "cleaning", "transformations",
           "sales_analysis", "rental_analysis", "investment_kpis"]


def latest(folder: str, name: str) -> str:
    """Newest retrieval of a raw file, as a path relative to the project root."""
    matches = sorted((ROOT / "data" / "raw" / folder).glob(f"*/{name}"))
    if not matches:
        raise FileNotFoundError(f"No raw file {folder}/*/{name}; run the download script first")
    return matches[-1].relative_to(ROOT).as_posix()


def build(database: Path = DATABASE) -> None:
    os.chdir(ROOT)  # SQL files use paths relative to the project root
    database.parent.mkdir(parents=True, exist_ok=True)
    database.unlink(missing_ok=True)  # derived file: always rebuilt from raw
    sales_file = latest("sales_hf", "dld_sales_transactions.parquet")
    with duckdb.connect(str(database)) as con:
        for script in SCRIPTS:
            sql = (ROOT / "sql" / f"{script}.sql").read_text(encoding="utf-8")
            con.execute(sql.replace("{sales_file}", sales_file))
            print(f"ran sql/{script}.sql")
        for table in ["fact_sale", "fact_rent", "dim_area", "yield_segment", "area_kpi"]:
            print(f"{table}: {con.execute(f'SELECT count(*) FROM {table}').fetchall()[0][0]:,} rows")


if __name__ == "__main__":
    build()
