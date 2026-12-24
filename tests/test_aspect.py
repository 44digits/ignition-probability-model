"""Tests for aspect_components."""

import numpy as np
import pytest

from risk_core.aspect import aspect_components


def test_cardinal_directions():
    sin, cos = aspect_components([0.0, 90.0, 180.0, 270.0])
    assert sin == pytest.approx([0.0, 1.0, 0.0, -1.0], abs=1e-12)
    assert cos == pytest.approx([1.0, 0.0, -1.0, 0.0], abs=1e-12)


def test_near_north_values_average_to_north_not_south():
    # A plain mean of 359 and 1 is 180 (south). The component means point north.
    sin, cos = aspect_components([359.0, 1.0])
    mean_direction = np.rad2deg(np.arctan2(sin.mean(), cos.mean())) % 360
    assert min(mean_direction, 360 - mean_direction) == pytest.approx(0.0, abs=1e-9)


def test_flat_and_missing_cells_are_nan():
    sin, cos = aspect_components([-1.0, float("nan")])
    assert np.isnan(sin).all()
    assert np.isnan(cos).all()
