"""Pure Python core shared by the pipeline, ArcGIS Pro and QGIS.

Rules:
- Never import arcpy or qgis here (tests/test_no_gis_imports.py enforces this).
- Use only NumPy (and, if needed, pandas or SciPy). No GeoPandas, Rasterio or Fiona:
  they bundle their own GDAL, which can clash with the GIS program's copy.
- Inputs and outputs are plain data: dicts of arrays keyed by feature name.
"""

from risk_core.aspect import aspect_components
from risk_core.ignition import LogisticModel, score_ignition

__all__ = ["LogisticModel", "aspect_components", "score_ignition"]
