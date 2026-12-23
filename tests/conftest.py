import sys
from pathlib import Path

import duckdb
import pytest

ROOT = Path(__file__).resolve().parents[1]
for folder in ("data_ingestion", "preprocessing", "analytics", "modeling", "geospatial"):
    sys.path.insert(0, str(ROOT / "src" / folder))

DATABASE = ROOT / "data" / "processed" / "dubai.duckdb"


def sql(name: str) -> str:
    return (ROOT / "sql" / f"{name}.sql").read_text(encoding="utf-8")


@pytest.fixture(scope="session")
def db():
    """The built database. Data-dependent tests are skipped when it does not exist."""
    if not DATABASE.exists():
        pytest.skip("run src/run_pipeline.py first")
    with duckdb.connect(str(DATABASE), read_only=True) as con:
        yield con
