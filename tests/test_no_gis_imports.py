"""The core and pipeline must never import arcpy or qgis (architecture rule 2)."""

import ast
from pathlib import Path

import pytest

SRC = Path(__file__).resolve().parents[1] / "src"
FORBIDDEN = {"arcpy", "qgis"}
# Packages that bundle their own GDAL and may clash inside a GIS program.
NOT_IN_CORE = {"geopandas", "rasterio", "fiona", "osgeo", "sklearn", "statsmodels", "xarray"}


def imported_roots(path: Path) -> set[str]:
    """Return the top-level package of every import in a file."""
    tree = ast.parse(path.read_text(encoding="utf-8"), filename=str(path))
    roots: set[str] = set()
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            roots.update(alias.name.split(".")[0] for alias in node.names)
        elif isinstance(node, ast.ImportFrom) and node.module and node.level == 0:
            roots.add(node.module.split(".")[0])
    return roots


SRC_FILES = sorted(SRC.rglob("*.py"))
CORE_FILES = sorted((SRC / "risk_core").rglob("*.py"))


def test_there_are_files_to_check():
    assert CORE_FILES, "no files found under src/risk_core"


@pytest.mark.parametrize("path", SRC_FILES, ids=lambda p: str(p.relative_to(SRC)))
def test_no_gis_imports_under_src(path):
    assert not imported_roots(path) & FORBIDDEN


@pytest.mark.parametrize("path", CORE_FILES, ids=lambda p: str(p.relative_to(SRC)))
def test_core_uses_only_gis_safe_packages(path):
    assert not imported_roots(path) & NOT_IN_CORE


def test_checker_catches_a_forbidden_import(tmp_path):
    bad = tmp_path / "bad.py"
    bad.write_text("import os\nfrom qgis.core import QgsFeature\nimport arcpy.da\n")
    assert imported_roots(bad) & FORBIDDEN == {"arcpy", "qgis"}
