"""Rebuild everything from the raw files, in order. Stops at the first failing step.

    python src/run_pipeline.py              # raw files already downloaded
    python src/run_pipeline.py --download   # fetch raw files first
"""
from __future__ import annotations

import argparse
import subprocess
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
STEPS = [
    "src/preprocessing/decode_monthly.py",
    "src/analytics/build.py",
    "src/analytics/score.py",
    "src/modeling/clustering.py",
    "src/modeling/forecasting.py",
    "src/analytics/statistics_tests.py",
    "src/geospatial/boundaries.py",
    "src/validation/quality.py",
    "src/analytics/export.py",
    "src/validation/model_report.py",
]


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--download", action="store_true")
    args = parser.parse_args()
    steps = (["src/data_ingestion/download.py"] if args.download else []) + STEPS
    log = ROOT / "logs" / "pipeline.log"
    log.parent.mkdir(exist_ok=True)
    with log.open("w", encoding="utf-8") as handle:
        for step in steps:
            started = time.time()
            result = subprocess.run([sys.executable, "-X", "utf8", str(ROOT / step)], cwd=ROOT,
                                    stdout=handle, stderr=subprocess.STDOUT)
            print(f"{step}: exit {result.returncode} in {time.time() - started:.0f}s", flush=True)
            if result.returncode:
                raise SystemExit(f"Pipeline stopped. See {log}")


if __name__ == "__main__":
    main()
