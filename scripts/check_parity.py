"""Compare adapter output CSVs with a reference CSV and fail outside tolerance.

Examples (fixture):
  uv run python scripts/check_parity.py \
      tests/fixtures/expected_scores_NOT_REAL.csv \
      reports/parity/arcgis.csv reports/parity/qgis.csv --field p_ignition

Tolerances come from config.yaml (parity section) unless --rtol is given.
Exit code 0 if every comparison passes, 1 otherwise.
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

import pandas as pd
import yaml

from pipeline.parity import compare

ROOT = Path(__file__).resolve().parents[1]


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("reference", type=Path)
    parser.add_argument("candidates", type=Path, nargs="+")
    parser.add_argument("--field", action="append", required=True, help="repeat for several")
    parser.add_argument("--rtol", type=float, help="override config.yaml for every field")
    parser.add_argument("--config", type=Path, default=ROOT / "config.yaml")
    args = parser.parse_args(argv)

    config = yaml.safe_load(args.config.read_text(encoding="utf-8"))["parity"]
    reference = pd.read_csv(args.reference)
    failed = False
    print(f"{'candidate':<28} {'field':<16} {'units':>6} {'max rel diff':>14} {'rtol':>9}  result")
    for path in args.candidates:
        candidate = pd.read_csv(path)
        for field in args.field:
            rtol = args.rtol if args.rtol is not None else config[field]["rtol"]
            result = compare(reference, candidate, field, rtol)
            status = "PASS" if result.passed else "FAIL"
            print(
                f"{path.name:<28} {field:<16} {result.units:>6} "
                f"{result.max_rel_diff:>14.3e} {rtol:>9.1e}  {status}"
            )
            for problem in result.problems:
                print(f"    - {problem}")
            failed |= not result.passed
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
