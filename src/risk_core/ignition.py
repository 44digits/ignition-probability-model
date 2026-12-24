"""Ignition scoring. Pure Python: never import arcpy or qgis here."""

from __future__ import annotations

from collections.abc import Mapping
from typing import TypedDict

import numpy as np
from numpy.typing import ArrayLike


class LogisticModel(TypedDict):
    """A logistic regression trained in the project environment and saved as JSON.

    Features were standardized before training, so each feature is turned into
    (value - mean) / scale before its coefficient is applied.
    """

    intercept: float
    coefficients: dict[str, float]
    means: dict[str, float]
    scales: dict[str, float]
    negative_sampling_rate: float


def _check_model(model: LogisticModel) -> None:
    """Raise if the model dictionary is incomplete or has impossible values."""
    rate = model["negative_sampling_rate"]
    if not 0 < rate <= 1:
        raise ValueError("negative_sampling_rate must be in (0, 1]")
    names = set(model["coefficients"])
    for part in ("means", "scales"):
        absent = names - set(model[part])
        if absent:
            raise KeyError(f"Model {part} missing for: {sorted(absent)}")
    bad_scales = [n for n in names if not model["scales"][n] > 0]
    if bad_scales:
        raise ValueError(f"Scales must be positive for: {sorted(bad_scales)}")


def score_ignition(features: Mapping[str, ArrayLike], model: LogisticModel) -> np.ndarray:
    """Return calibrated ignition probability for each unit.

    Training kept every ignition but only a share (the sampling rate r) of the
    non-ignitions. That multiplies the odds of an ignition by 1/r. Adding log(r)
    to the intercept undoes it, so the output is a probability on the real scale.

    Rows with any missing (NaN) feature return NaN.
    """
    _check_model(model)
    missing = set(model["coefficients"]) - set(features)
    if missing:
        raise KeyError(f"Missing features: {sorted(missing)}")

    columns = {name: np.asarray(features[name], dtype=float) for name in model["coefficients"]}
    sizes = {values.shape for values in columns.values()}
    if len(sizes) > 1:
        raise ValueError(f"Feature arrays differ in shape: {sorted(sizes)}")
    shape = sizes.pop() if sizes else (0,)

    log_odds = np.full(shape, model["intercept"] + np.log(model["negative_sampling_rate"]))
    for name, beta in model["coefficients"].items():
        standardized = (columns[name] - model["means"][name]) / model["scales"][name]
        log_odds += beta * standardized

    # Logistic function 1 / (1 + exp(-x)), written as exp(-log(1 + exp(-x))) so that
    # very negative log-odds give 0.0 instead of an overflow warning. NaN rows are
    # expected (missing features), so NumPy's "invalid value" warning is silenced.
    with np.errstate(invalid="ignore"):
        return np.exp(-np.logaddexp(0.0, -log_odds))
