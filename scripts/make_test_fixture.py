"""Build the made-up test fixture used to check both GIS adapters.

Everything this writes is TEST DATA, NOT REAL: invented cells, invented feature
values and an invented model. It exists only so ArcGIS Pro, QGIS and the core can
be run on identical inputs and their outputs compared.

Run:  uv run python scripts/make_test_fixture.py
"""

from __future__ import annotations

import json
import math
from pathlib import Path

import geopandas as gpd
import pandas as pd
from shapely.geometry import box

from risk_core.ignition import score_ignition

FIXTURES = Path(__file__).resolve().parents[1] / "tests" / "fixtures"
GRID_PATH = FIXTURES / "test_grid_NOT_REAL.gpkg"
MODEL_PATH = FIXTURES / "test_model_NOT_REAL.json"
EXPECTED_PATH = FIXTURES / "expected_scores_NOT_REAL.csv"

CELL_M = 4000.0  # 4 km, the same cell size as gridMET
ORIGIN_X, ORIGIN_Y = 0.0, 0.0  # arbitrary EPSG:3310 origin; not a real place

# Hand-picked values. Row 5 has a missing vpd to check null handling end to end.
WIND = [2.0, 4.5, 7.0, 3.0, 9.5, 5.5, 1.0, 6.0, 11.0]  # m/s
VPD = [0.8, 1.2, 2.5, 1.0, None, 1.8, 0.5, 2.0, 3.2]  # kPa
LINE = [500.0, 1200.0, 3000.0, 0.0, 4500.0, 800.0, 250.0, 2000.0, 6000.0]  # m

TEST_MODEL = {
    "_note": "TEST DATA, NOT REAL. Invented coefficients for adapter checks only.",
    "intercept": -3.0,
    "coefficients": {"wind_speed": 0.8, "vpd": 0.5, "line_length_m": 0.6},
    "means": {"wind_speed": 5.0, "vpd": 1.5, "line_length_m": 2000.0},
    "scales": {"wind_speed": 3.0, "vpd": 0.8, "line_length_m": 1800.0},
    "negative_sampling_rate": 0.05,
}


def build_grid() -> gpd.GeoDataFrame:
    """Return a 3 x 3 grid of 4 km cells with invented feature values."""
    rows = []
    for i in range(9):
        col, row = i % 3, i // 3
        x0 = ORIGIN_X + col * CELL_M
        y0 = ORIGIN_Y - (row + 1) * CELL_M
        rows.append(
            {
                "unit_id": i + 1,
                "wind_speed": WIND[i],
                "vpd": VPD[i],
                "line_length_m": LINE[i],
                "geometry": box(x0, y0, x0 + CELL_M, y0 + CELL_M),
            }
        )
    return gpd.GeoDataFrame(rows, crs="EPSG:3310")


def main() -> None:
    FIXTURES.mkdir(parents=True, exist_ok=True)
    grid = build_grid()
    grid.to_file(GRID_PATH, layer="test_grid_not_real", driver="GPKG")
    MODEL_PATH.write_text(json.dumps(TEST_MODEL, indent=2) + "\n", encoding="utf-8")

    features = {name: grid[name].astype(float).to_numpy() for name in TEST_MODEL["coefficients"]}
    scores = score_ignition(features, TEST_MODEL)
    expected = pd.DataFrame({"unit_id": grid["unit_id"], "p_ignition": scores})
    expected.to_csv(EXPECTED_PATH, index=False, float_format="%.17g", na_rep="")

    assert math.isnan(scores[4]), "row with missing vpd should score NaN"
    print(f"Wrote {GRID_PATH.name}, {MODEL_PATH.name}, {EXPECTED_PATH.name}")


if __name__ == "__main__":
    main()
