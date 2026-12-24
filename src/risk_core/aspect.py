"""Aspect helpers. Aspect is circular, so it is never averaged as plain degrees."""

from __future__ import annotations

import numpy as np
from numpy.typing import ArrayLike


def aspect_components(aspect_degrees: ArrayLike) -> tuple[np.ndarray, np.ndarray]:
    """Return (sine, cosine) of aspect given in degrees clockwise from north.

    Sine is the east-west component (east = +1), cosine the north-south
    component (north = +1). 359 and 1 degrees both face north and get nearly
    identical components, which a plain average of degrees would get wrong
    (it gives 180, due south). Flat cells (negative aspect, as GIS tools
    usually code them) and NaN return NaN.
    """
    degrees = np.asarray(aspect_degrees, dtype=float)
    radians = np.deg2rad(np.where(degrees < 0, np.nan, degrees))
    return np.sin(radians), np.cos(radians)
