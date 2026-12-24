# GIS adapters: by-hand steps

Both adapters are **UNTESTED** until they have been run in their GIS qube and the output
CSVs committed. Neither GIS program runs in the development qube.

Each adapter reads the analysis units, calls `risk_core.score_ignition()`, and writes a
scored copy plus a parity CSV (`unit_id, p_ignition`). All math is in `src/risk_core`.

## ArcGIS Pro (Windows qube)

Known: Python 3.13.13, NumPy 2.3.5. ArcGIS Pro version still to record.

1. Pull the repo: `git pull`
2. One-time: clone the default environment. Never modify `arcgispro-py3`.
   - ArcGIS Pro > Settings > Package Manager > Environment Manager > clone `arcgispro-py3`,
     name it `risk-core`, and make it active. Or in the Python Command Prompt:
     `conda create --clone arcgispro-py3 --name risk-core` then `proswap risk-core`
3. One-time, in the Python Command Prompt with `risk-core` active, from the repo root:
   `pip install -e . --no-deps`
   (`--no-deps` keeps pip from touching ArcGIS Pro's own NumPy and pandas.)
4. Record the version: `python -c "import arcpy; print(arcpy.GetInstallInfo()['Version'])"`
5. Run on the fixture, from the repo root: `python gis\arcgis\run_fixture.py`
6. Check: `reports\parity\arcgis.csv` exists, 9 rows, unit 5 empty.
7. Commit and push only `reports/parity/arcgis.csv`, after `git status` and `git diff --staged`.

Optional: add the toolbox in ArcGIS Pro (Catalog > Toolboxes > Add Toolbox >
`gis\arcgis\risk_tools.pyt`) and run **Score ignition probability** on the fixture layer
`tests\fixtures\test_grid_NOT_REAL.gpkg\main.test_grid_not_real`.

## QGIS (GIS qube)

Known: Python 3.13.5, NumPy 2.2.4. QGIS version still to record.

1. Pull the repo: `git pull`
2. Record the version: `qgis_process --version` (also printed by the run script)
3. Run on the fixture, from the repo root: `bash gis/qgis/run_fixture.sh`
   - The script sets `RISK_CORE_SRC` to the repo's `src` and `QT_QPA_PLATFORM=offscreen`.
   - If `qgis_process run <script.py>` is not accepted by this QGIS version, load the
     script instead: Processing Toolbox > Python > Add Script to Toolbox >
     `gis/qgis/score_ignition.py`, then run **Score ignition probability** with
     `RISK_CORE_SRC` set in Settings > Options > System > Environment.
4. Check: `reports/parity/qgis.csv` exists, 9 rows, unit 5 empty.
5. Commit and push only `reports/parity/qgis.csv`, after `git status` and `git diff --staged`.

## Parity check (development qube)

After both CSVs are pulled:

```bash
uv run python scripts/check_parity.py tests/fixtures/expected_scores_NOT_REAL.csv reports/parity/arcgis.csv reports/parity/qgis.csv --field p_ignition
```

Pass means each adapter matches the core within 1e-9 relative, with the same units and
the same missing values. If it fails, find the cause before changing anything.
