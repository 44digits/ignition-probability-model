"""Tests for the parity comparison."""

import math

import pandas as pd

from pipeline.parity import compare


def table(values, ids=(1, 2, 3)):
    return pd.DataFrame({"unit_id": list(ids), "p": values})


def test_identical_tables_pass():
    result = compare(table([0.1, 0.2, math.nan]), table([0.1, 0.2, math.nan]), "p", 1e-9)
    assert result.passed
    assert result.max_rel_diff == 0.0


def test_row_order_does_not_matter():
    ref = table([0.1, 0.2, 0.3])
    cand = table([0.3, 0.1, 0.2], ids=(3, 1, 2))
    assert compare(ref, cand, "p", 1e-9).passed


def test_difference_inside_tolerance_passes():
    # |0.1 - 0.1000000000001| / 0.1000000000001 is about 1e-12
    assert compare(table([0.1, 0.2, 0.3]), table([0.1000000000001, 0.2, 0.3]), "p", 1e-9).passed


def test_difference_outside_tolerance_fails():
    result = compare(table([0.1, 0.2, 0.3]), table([0.1, 0.2, 0.31]), "p", 1e-9)
    assert not result.passed
    assert result.max_rel_diff > 0.03


def test_nan_in_one_table_only_fails():
    result = compare(table([0.1, 0.2, math.nan]), table([0.1, 0.2, 0.3]), "p", 1e-9)
    assert not result.passed


def test_different_unit_sets_fail():
    result = compare(table([0.1, 0.2, 0.3]), table([0.1, 0.2, 0.3], ids=(1, 2, 4)), "p", 1e-9)
    assert not result.passed


def test_duplicate_ids_fail():
    result = compare(table([0.1, 0.2, 0.3]), table([0.1, 0.2, 0.3], ids=(1, 1, 2)), "p", 1e-9)
    assert not result.passed


def test_missing_field_fails():
    cand = pd.DataFrame({"unit_id": [1, 2, 3], "other": [0.1, 0.2, 0.3]})
    assert not compare(table([0.1, 0.2, 0.3]), cand, "p", 1e-9).passed


def test_zeros_count_as_equal():
    assert compare(table([0.0, 0.2, 0.3]), table([0.0, 0.2, 0.3]), "p", 1e-9).passed
