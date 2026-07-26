import numpy as np
import pandas as pd
import pytest

from uk_cgt_paper.geography import (
    aggregate_original_households,
    allocate_donors,
    reconcile_to_national,
    weighted_isotonic,
)


def test_original_aggregation():
    weights = np.array([[1, 2], [3, 4]], dtype=float)
    values = np.array([10, 20], dtype=float)
    assert np.array_equal(aggregate_original_households(weights, values), [50, 110])
    with pytest.raises(ValueError):
        aggregate_original_households(weights, np.array([1]))


def test_donor_allocation_preserves_total_and_uses_region_fallback():
    out = allocate_donors(
        pd.Series(["A", "B", "C"]),
        pd.Series(["X", "X", "Y"]),
        np.array([1, 3, 4], dtype=float),
        pd.Series(["A", ""]),
        pd.Series(["X", "X"]),
        np.array([2, 4], dtype=float),
        np.array([10, 5], dtype=float),
    )
    assert np.allclose(out, [25, 15, 0])
    assert out.sum() == pytest.approx(40)


def test_national_reconciliation_preserves_shares():
    local, factor = reconcile_to_national(np.array([2.0, 3.0]), 10.0)
    assert factor == pytest.approx(2)
    assert np.allclose(local, [4, 6])
    with pytest.raises(ValueError):
        reconcile_to_national(np.zeros(2), 1)


def test_weighted_isotonic_pools_violations():
    fitted = weighted_isotonic(
        np.array([1.0, 4.0, 2.0, 5.0]), np.array([1.0, 1.0, 2.0, 1.0])
    )
    assert np.allclose(fitted, [1.0, 8 / 3, 8 / 3, 5.0])
    assert np.all(np.diff(fitted) >= 0)
