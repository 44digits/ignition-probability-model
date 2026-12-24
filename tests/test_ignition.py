"""Tests for score_ignition, with answers worked out by hand in the comments."""

import math
import warnings

import numpy as np
import pytest

from risk_core.ignition import LogisticModel, score_ignition


def one_feature_model(
    intercept: float = 0.0,
    beta: float = 1.0,
    mean: float = 0.0,
    scale: float = 1.0,
    rate: float = 1.0,
) -> LogisticModel:
    return {
        "intercept": intercept,
        "coefficients": {"x": beta},
        "means": {"x": mean},
        "scales": {"x": scale},
        "negative_sampling_rate": rate,
    }


def test_zero_log_odds_gives_one_half():
    # log-odds = 0 -> odds = 1 -> p = 1 / (1 + 1) = 0.5
    p = score_ignition({"x": [0.0]}, one_feature_model())
    assert p[0] == pytest.approx(0.5, rel=1e-12)


def test_log_three_gives_three_quarters():
    # log-odds = ln 3 -> odds = 3 -> p = 3 / (3 + 1) = 0.75
    p = score_ignition({"x": [math.log(3.0)]}, one_feature_model())
    assert p[0] == pytest.approx(0.75, rel=1e-12)


def test_standardization_uses_mean_and_scale():
    # z = (14 - 10) / 2 = 2; log-odds = 0.5 * 2 = 1; p = 1 / (1 + e^-1) = 0.7310585786...
    model = one_feature_model(beta=0.5, mean=10.0, scale=2.0)
    p = score_ignition({"x": [14.0]}, model)
    assert p[0] == pytest.approx(1.0 / (1.0 + math.exp(-1.0)), rel=1e-12)
    assert p[0] == pytest.approx(0.7310585786300049, rel=1e-12)


def test_two_features_add_on_log_odds_scale():
    # log-odds = -2 + 1*1 + (-0.5)*2 = -2; p = 1 / (1 + e^2) = 0.1192029220...
    model: LogisticModel = {
        "intercept": -2.0,
        "coefficients": {"a": 1.0, "b": -0.5},
        "means": {"a": 0.0, "b": 0.0},
        "scales": {"a": 1.0, "b": 1.0},
        "negative_sampling_rate": 1.0,
    }
    p = score_ignition({"a": [1.0], "b": [2.0]}, model)
    assert p[0] == pytest.approx(0.11920292202211755, rel=1e-12)


def test_rate_one_means_no_correction():
    # log(1) = 0, so the intercept is unchanged.
    p = score_ignition({"x": [0.0]}, one_feature_model(intercept=0.3, rate=1.0))
    assert p[0] == pytest.approx(1.0 / (1.0 + math.exp(-0.3)), rel=1e-12)


def test_sampling_correction_shifts_log_odds_by_log_rate():
    # Uncorrected log-odds 0 (p = 0.5). With r = 0.1, log-odds = ln 0.1,
    # odds = 0.1, p = 0.1 / 1.1 = 0.0909...
    p = score_ignition({"x": [0.0]}, one_feature_model(rate=0.1))
    assert p[0] == pytest.approx(0.1 / 1.1, rel=1e-12)
    log_odds = math.log(p[0] / (1.0 - p[0]))
    assert log_odds == pytest.approx(math.log(0.1), rel=1e-12)


def test_nan_feature_gives_nan_only_for_that_row():
    with warnings.catch_warnings():
        warnings.simplefilter("error")
        p = score_ignition({"x": [0.0, float("nan"), 0.0]}, one_feature_model())
    assert np.isnan(p[1])
    assert p[0] == pytest.approx(0.5)
    assert p[2] == pytest.approx(0.5)


def test_extreme_log_odds_stay_in_bounds_without_warnings():
    with warnings.catch_warnings():
        warnings.simplefilter("error")
        p = score_ignition({"x": [-1000.0, 1000.0]}, one_feature_model())
    assert p[0] == 0.0
    assert p[1] == 1.0


def test_extra_features_are_ignored():
    p = score_ignition({"x": [0.0], "unused": [99.0]}, one_feature_model())
    assert p[0] == pytest.approx(0.5)


def test_missing_feature_raises():
    with pytest.raises(KeyError, match="Missing features"):
        score_ignition({"y": [0.0]}, one_feature_model())


@pytest.mark.parametrize("rate", [0.0, -0.1, 1.5])
def test_bad_sampling_rate_raises(rate):
    with pytest.raises(ValueError, match="negative_sampling_rate"):
        score_ignition({"x": [0.0]}, one_feature_model(rate=rate))


def test_zero_scale_raises():
    with pytest.raises(ValueError, match="Scales must be positive"):
        score_ignition({"x": [0.0]}, one_feature_model(scale=0.0))


def test_missing_mean_raises():
    model = one_feature_model()
    model["means"] = {}
    with pytest.raises(KeyError, match="means"):
        score_ignition({"x": [0.0]}, model)


def test_mismatched_lengths_raise():
    model: LogisticModel = {
        "intercept": 0.0,
        "coefficients": {"a": 1.0, "b": 1.0},
        "means": {"a": 0.0, "b": 0.0},
        "scales": {"a": 1.0, "b": 1.0},
        "negative_sampling_rate": 1.0,
    }
    with pytest.raises(ValueError, match="differ in shape"):
        score_ignition({"a": [0.0, 1.0], "b": [0.0]}, model)


def test_accepts_python_lists_of_ints():
    # Adapters pass plain lists read from attribute tables.
    p = score_ignition({"x": [0, 0]}, one_feature_model())
    assert p.dtype == float
    assert p.tolist() == pytest.approx([0.5, 0.5])
