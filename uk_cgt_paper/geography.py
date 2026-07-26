"""Constituency aggregation helpers.

The local weight matrix covers the original Enhanced FRS households. Synthetic
CGT upper-tail donors are appended later, so their calibrated national mass is
added separately using retained OA-derived constituency codes. Donors without
a code are distributed within their country/region in proportion to matrix
household mass.
"""

from __future__ import annotations

import numpy as np
import pandas as pd


def weighted_isotonic(values: np.ndarray, weights: np.ndarray) -> np.ndarray:
    """Return a non-decreasing weighted least-squares fit (PAVA)."""
    if values.ndim != 1 or weights.ndim != 1 or len(values) != len(weights):
        raise ValueError("values and weights must be equal-length vectors")
    if np.any(weights <= 0):
        raise ValueError("weights must be positive")
    blocks = [[i, i, float(values[i]), float(weights[i])] for i in range(len(values))]
    i = 0
    while i < len(blocks) - 1:
        if blocks[i][2] <= blocks[i + 1][2]:
            i += 1
            continue
        total_weight = blocks[i][3] + blocks[i + 1][3]
        mean = (
            blocks[i][2] * blocks[i][3] + blocks[i + 1][2] * blocks[i + 1][3]
        ) / total_weight
        blocks[i : i + 2] = [
            [blocks[i][0], blocks[i + 1][1], mean, total_weight]
        ]
        i = max(i - 1, 0)
    fitted = np.empty(len(values), dtype=float)
    for start, end, mean, _ in blocks:
        fitted[start : end + 1] = mean
    return fitted


def aggregate_original_households(
    weights: np.ndarray, values: np.ndarray
) -> np.ndarray:
    """Aggregate unweighted household values with constituency weights."""
    if weights.ndim != 2 or values.ndim != 1:
        raise ValueError("weights must be 2D and values must be 1D")
    if weights.shape[1] != len(values):
        raise ValueError(
            f"matrix has {weights.shape[1]} households but values have {len(values)}"
        )
    return weights @ values


def reconcile_to_national(local_totals: np.ndarray, national_total: float) -> tuple:
    """Benchmark small-area totals to a national aggregate, preserving shares."""
    projected = float(local_totals.sum())
    if projected == 0:
        raise ValueError("cannot reconcile a zero projected total")
    factor = float(national_total) / projected
    reconciled = local_totals * factor
    if not np.isclose(reconciled.sum(), national_total, rtol=1e-12, atol=1e-5):
        raise AssertionError("national reconciliation failed")
    return reconciled, factor


def allocate_donors(
    constituency_codes: pd.Series,
    constituency_regions: pd.Series,
    constituency_households: np.ndarray,
    donor_codes: pd.Series,
    donor_regions: pd.Series,
    donor_weights: np.ndarray,
    donor_values: np.ndarray,
) -> np.ndarray:
    """Return donor-weighted constituency totals with exact mass preservation."""
    if len(donor_weights) != len(donor_values):
        raise ValueError("donor weights and values must have equal length")
    out = np.zeros(len(constituency_codes), dtype=float)
    code_position = {code: i for i, code in enumerate(constituency_codes)}

    for code, region, weight, value in zip(
        donor_codes, donor_regions, donor_weights, donor_values
    ):
        contribution = float(weight) * float(value)
        if code in code_position:
            out[code_position[code]] += contribution
            continue
        eligible = constituency_regions.eq(region).to_numpy()
        mass = constituency_households[eligible]
        if not eligible.any() or mass.sum() <= 0:
            raise ValueError(f"no constituency allocation basis for donor region {region}")
        out[eligible] += contribution * mass / mass.sum()

    expected = float(np.dot(donor_weights, donor_values))
    if not np.isclose(out.sum(), expected, rtol=1e-10, atol=1e-6):
        raise AssertionError("donor allocation does not preserve the national total")
    return out
