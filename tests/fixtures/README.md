# Test fixtures: TEST DATA, NOT REAL

Every file here with `NOT_REAL` in its name is invented. The cells sit at an arbitrary
origin in EPSG:3310, not at a real place. The feature values and the model coefficients
were made up by hand. Nothing here comes from or describes any utility.

| File | Contents |
|---|---|
| `test_grid_NOT_REAL.gpkg` | 3 x 3 grid of 4 km cells, layer `test_grid_not_real`, fields `unit_id`, `wind_speed`, `vpd`, `line_length_m`. Unit 5 has a missing `vpd`. |
| `test_model_NOT_REAL.json` | Invented logistic model in the shape `score_ignition()` expects |
| `expected_scores_NOT_REAL.csv` | `p_ignition` from the core alone, the reference for the parity check |

Rebuild: `uv run python scripts/make_test_fixture.py`
