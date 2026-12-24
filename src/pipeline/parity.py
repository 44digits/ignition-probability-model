"""Compare a GIS adapter's output CSV with a reference CSV, unit by unit."""

from __future__ import annotations

from dataclasses import dataclass

import numpy as np
import pandas as pd


@dataclass
class ParityResult:
    field: str
    units: int
    max_rel_diff: float
    rtol: float
    problems: list[str]

    @property
    def passed(self) -> bool:
        return not self.problems


def compare(
    reference: pd.DataFrame,
    candidate: pd.DataFrame,
    field: str,
    rtol: float,
    key: str = "unit_id",
) -> ParityResult:
    """Check that candidate matches reference for one field within a relative tolerance.

    Fails on: duplicate or mismatched unit IDs, a missing value in one table but
    not the other, or any relative difference above rtol. Relative difference is
    |a - b| / max(|a|, |b|), and 0 when both are 0.
    """
    problems: list[str] = []
    for name, table in (("reference", reference), ("candidate", candidate)):
        for column in (key, field):
            if column not in table.columns:
                problems.append(f"{name} has no column '{column}'")
        if key in table.columns and table[key].duplicated().any():
            problems.append(f"{name} has duplicate {key} values")
    if problems:
        return ParityResult(field, 0, float("nan"), rtol, problems)

    ref_ids, cand_ids = set(reference[key]), set(candidate[key])
    if ref_ids != cand_ids:
        only_ref = sorted(ref_ids - cand_ids)[:10]
        only_cand = sorted(cand_ids - ref_ids)[:10]
        problems.append(
            f"{key} sets differ: only in reference {only_ref}, only in candidate {only_cand}"
        )

    merged = reference[[key, field]].merge(
        candidate[[key, field]], on=key, suffixes=("_ref", "_cand")
    )
    a = merged[f"{field}_ref"].to_numpy(dtype=float)
    b = merged[f"{field}_cand"].to_numpy(dtype=float)

    nan_mismatch = np.isnan(a) != np.isnan(b)
    if nan_mismatch.any():
        ids = merged.loc[nan_mismatch, key].tolist()[:10]
        problems.append(f"missing in one table but not the other for {key} {ids}")

    both = ~np.isnan(a) & ~np.isnan(b)
    denom = np.maximum(np.abs(a[both]), np.abs(b[both]))
    diff = np.abs(a[both] - b[both])
    rel = np.divide(diff, denom, out=np.zeros_like(diff), where=denom > 0)
    max_rel = float(rel.max()) if rel.size else 0.0
    if max_rel > rtol:
        worst = merged.loc[both, key].to_numpy()[rel > rtol].tolist()[:10]
        problems.append(f"relative difference above {rtol:g} for {key} {worst}")

    return ParityResult(field, len(merged), max_rel, rtol, problems)
