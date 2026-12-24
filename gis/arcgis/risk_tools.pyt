"""ArcGIS Pro toolbox: Risk Tools.

UNTESTED: written outside ArcGIS Pro. Not yet run in the Windows qube.

This adapter only reads layers, calls the core, and writes results. All math is
in src/risk_core. Make the core importable in one of two ways:
  1. pip install -e . --no-deps   in a clone of arcgispro-py3 (never the default env), or
  2. set RISK_CORE_SRC to the repo's src folder before starting ArcGIS Pro.
"""

import csv
import json
import math
import os
import sys

import arcpy

if os.environ.get("RISK_CORE_SRC"):
    sys.path.insert(0, os.environ["RISK_CORE_SRC"])
from risk_core.ignition import score_ignition  # noqa: E402


class Toolbox:
    def __init__(self):
        self.label = "Risk Tools"
        self.alias = "risk"
        self.tools = [ScoreIgnition]


class ScoreIgnition:
    def __init__(self):
        self.label = "Score ignition probability"
        self.description = (
            "Scores each analysis unit with a logistic ignition model saved as JSON. "
            "Adds the field p_ignition. Units with any missing feature get NULL."
        )
        self.canRunInBackground = True

    def getParameterInfo(self):
        units = arcpy.Parameter(
            name="units",
            displayName="Analysis units",
            direction="Input",
            datatype="GPFeatureLayer",
            parameterType="Required",
        )
        model = arcpy.Parameter(
            name="model",
            displayName="Model file (JSON)",
            direction="Input",
            datatype="DEFile",
            parameterType="Required",
        )
        model.filter.list = ["json"]
        output = arcpy.Parameter(
            name="output",
            displayName="Scored units",
            direction="Output",
            datatype="DEFeatureClass",
            parameterType="Required",
        )
        output_csv = arcpy.Parameter(
            name="output_csv",
            displayName="Parity table (CSV)",
            direction="Output",
            datatype="DEFile",
            parameterType="Optional",
        )
        output_csv.filter.list = ["csv"]
        return [units, model, output, output_csv]

    def execute(self, parameters, messages):
        units, model_path, output, output_csv = (p.valueAsText for p in parameters)
        with open(model_path, encoding="utf-8") as handle:
            model = json.load(handle)

        # 1. Read attributes into plain lists. NULL becomes NaN for the core.
        names = list(model["coefficients"])
        rows = {"unit_id": [], **{n: [] for n in names}}
        with arcpy.da.SearchCursor(units, ["unit_id", *names]) as cursor:
            for row in cursor:
                rows["unit_id"].append(row[0])
                for name, value in zip(names, row[1:], strict=True):
                    rows[name].append(float("nan") if value is None else float(value))
        if len(set(rows["unit_id"])) != len(rows["unit_id"]):
            raise ValueError("unit_id values must be unique")

        # 2. Call the core.
        scores = score_ignition({n: rows[n] for n in names}, model)
        by_id = {
            unit_id: (None if math.isnan(value) else float(value))
            for unit_id, value in zip(rows["unit_id"], scores, strict=True)
        }
        messages.addMessage(f"Scored {len(by_id)} units")

        # 3. Write the scored copy.
        arcpy.management.CopyFeatures(units, output)
        arcpy.management.AddField(output, "p_ignition", "DOUBLE")
        with arcpy.da.UpdateCursor(output, ["unit_id", "p_ignition"]) as cursor:
            for unit_id, _ in cursor:
                cursor.updateRow([unit_id, by_id[unit_id]])

        # 4. Optional parity table: unit_id, p_ignition (empty cell for NULL).
        if output_csv:
            write_parity_csv(output_csv, by_id)


def write_parity_csv(path, by_id):
    """Write unit_id and p_ignition with full float precision."""
    with open(path, "w", newline="", encoding="utf-8") as handle:
        writer = csv.writer(handle)
        writer.writerow(["unit_id", "p_ignition"])
        for unit_id in sorted(by_id):
            value = by_id[unit_id]
            writer.writerow([unit_id, "" if value is None else repr(value)])
