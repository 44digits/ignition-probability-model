"""Run the ArcGIS Score ignition tool on the test fixture, headless.

UNTESTED: written outside ArcGIS Pro.

Run from the repo root in the Windows qube, with the cloned ArcGIS Pro environment:
  "C:\\Program Files\\ArcGIS\\Pro\\bin\\Python\\Scripts\\propy.bat" gis\\arcgis\\run_fixture.py
(or the clone's python.exe). Writes reports/parity/arcgis.csv.
"""

import os
import sys
import tempfile

import arcpy

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
os.environ.setdefault("RISK_CORE_SRC", os.path.join(ROOT, "src"))
sys.path.insert(0, os.environ["RISK_CORE_SRC"])

GRID = os.path.join(ROOT, "tests", "fixtures", "test_grid_NOT_REAL.gpkg", "main.test_grid_not_real")
MODEL = os.path.join(ROOT, "tests", "fixtures", "test_model_NOT_REAL.json")
OUT_CSV = os.path.join(ROOT, "reports", "parity", "arcgis.csv")


def main():
    print("ArcGIS Pro", arcpy.GetInstallInfo()["Version"], "| Python", sys.version.split()[0])
    import numpy

    print("NumPy", numpy.__version__)

    scratch = tempfile.mkdtemp(prefix="risk_fixture_")
    gdb = arcpy.management.CreateFileGDB(scratch, "fixture.gdb")[0]
    arcpy.env.overwriteOutput = True

    arcpy.ImportToolbox(os.path.join(ROOT, "gis", "arcgis", "risk_tools.pyt"))
    layer = arcpy.management.MakeFeatureLayer(GRID, "units")[0]
    arcpy.risk.ScoreIgnition(layer, MODEL, os.path.join(gdb, "scored"), OUT_CSV)
    print(arcpy.GetMessages())
    print("Wrote", OUT_CSV)


if __name__ == "__main__":
    main()
