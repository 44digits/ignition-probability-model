#!/usr/bin/env bash
# Run the QGIS Score ignition tool on the test fixture, headless.
# UNTESTED: written outside QGIS.
#
# Run from the repo root in the GIS qube:  bash gis/qgis/run_fixture.sh
# Writes reports/parity/qgis.csv.
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/../.." && pwd)"
export RISK_CORE_SRC="${RISK_CORE_SRC:-$ROOT/src}"
export QT_QPA_PLATFORM="${QT_QPA_PLATFORM:-offscreen}"

SCRATCH="$(mktemp -d)"
trap 'rm -rf "$SCRATCH"' EXIT

qgis_process --version
python3 -c "import sys, numpy; print('Python', sys.version.split()[0], '| NumPy', numpy.__version__)"

qgis_process run "$ROOT/gis/qgis/score_ignition.py" -- \
  UNITS="$ROOT/tests/fixtures/test_grid_NOT_REAL.gpkg|layername=test_grid_not_real" \
  MODEL="$ROOT/tests/fixtures/test_model_NOT_REAL.json" \
  OUTPUT="$SCRATCH/scored.gpkg" \
  OUTPUT_CSV="$ROOT/reports/parity/qgis.csv"

echo "Wrote $ROOT/reports/parity/qgis.csv"
