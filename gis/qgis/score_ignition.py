"""QGIS Processing script: Score ignition probability.

UNTESTED: written outside QGIS. Not yet run in the GIS qube.

This adapter only reads layers, calls the core, and writes results. All math is
in src/risk_core. Set RISK_CORE_SRC to the repo's src folder before starting QGIS
or qgis_process.
"""

import csv
import json
import math
import os
import sys

from qgis.core import (
    Qgis,
    QgsFeature,
    QgsFeatureSink,
    QgsField,
    QgsFields,
    QgsProcessing,
    QgsProcessingAlgorithm,
    QgsProcessingException,
    QgsProcessingParameterFeatureSink,
    QgsProcessingParameterFeatureSource,
    QgsProcessingParameterFile,
    QgsProcessingParameterFileDestination,
)

if os.environ.get("RISK_CORE_SRC"):
    sys.path.insert(0, os.environ["RISK_CORE_SRC"])
from risk_core.ignition import score_ignition  # noqa: E402


def double_field(name):
    """Return a double field; QGIS 3.38 moved field types from QVariant to QMetaType."""
    if Qgis.QGIS_VERSION_INT >= 33800:
        from qgis.PyQt.QtCore import QMetaType

        return QgsField(name, QMetaType.Type.Double)
    from qgis.PyQt.QtCore import QVariant

    return QgsField(name, QVariant.Double)


def to_float(value):
    """Turn an attribute value into a float, with NULL as NaN."""
    if value is None or (hasattr(value, "isNull") and value.isNull()):
        return float("nan")
    return float(value)


class ScoreIgnition(QgsProcessingAlgorithm):
    def name(self):
        return "score_ignition"

    def displayName(self):
        return "Score ignition probability"

    def group(self):
        return "Risk Tools"

    def groupId(self):
        return "risk"

    def shortHelpString(self):
        return (
            "Scores each analysis unit with a logistic ignition model saved as JSON. "
            "Adds the field p_ignition. Units with any missing feature get NULL."
        )

    def createInstance(self):
        return ScoreIgnition()

    def initAlgorithm(self, config=None):
        self.addParameter(
            QgsProcessingParameterFeatureSource(
                "UNITS", "Analysis units", [QgsProcessing.SourceType.TypeVectorPolygon]
            )
        )
        self.addParameter(
            QgsProcessingParameterFile("MODEL", "Model file (JSON)", extension="json")
        )
        self.addParameter(QgsProcessingParameterFeatureSink("OUTPUT", "Scored units"))
        self.addParameter(
            QgsProcessingParameterFileDestination(
                "OUTPUT_CSV", "Parity table (CSV)", "CSV files (*.csv)", optional=True
            )
        )

    def processAlgorithm(self, parameters, context, feedback):
        source = self.parameterAsSource(parameters, "UNITS", context)
        model_path = self.parameterAsFile(parameters, "MODEL", context)
        csv_path = self.parameterAsFileOutput(parameters, "OUTPUT_CSV", context)
        with open(model_path, encoding="utf-8") as handle:
            model = json.load(handle)

        # 1. Read attributes into plain lists. NULL becomes NaN for the core.
        names = list(model["coefficients"])
        features = list(source.getFeatures())
        unit_ids = [f["unit_id"] for f in features]
        if len(set(unit_ids)) != len(unit_ids):
            raise QgsProcessingException("unit_id values must be unique")
        columns = {n: [to_float(f[n]) for f in features] for n in names}

        # 2. Call the core.
        scores = score_ignition(columns, model)
        values = [None if math.isnan(v) else float(v) for v in scores]
        feedback.pushInfo(f"Scored {len(values)} units")

        # 3. Write the scored copy.
        fields = QgsFields(source.fields())
        fields.append(double_field("p_ignition"))
        sink, output_id = self.parameterAsSink(
            parameters, "OUTPUT", context, fields, source.wkbType(), source.sourceCrs()
        )
        for feature, value in zip(features, values, strict=True):
            out = QgsFeature(fields)
            out.setGeometry(feature.geometry())
            out.setAttributes([*feature.attributes(), value])
            sink.addFeature(out, QgsFeatureSink.Flag.FastInsert)

        # 4. Optional parity table: unit_id, p_ignition (empty cell for NULL).
        results = {"OUTPUT": output_id}
        if csv_path:
            with open(csv_path, "w", newline="", encoding="utf-8") as handle:
                writer = csv.writer(handle)
                writer.writerow(["unit_id", "p_ignition"])
                for unit_id, value in sorted(zip(unit_ids, values, strict=True)):
                    writer.writerow([unit_id, "" if value is None else repr(value)])
            results["OUTPUT_CSV"] = csv_path
        return results
