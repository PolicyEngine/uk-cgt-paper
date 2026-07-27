from pathlib import Path

import numpy as np
import pytest

from uk_cgt_paper.extensions import (
    asset_exposure_allocation,
    cash_recapture_path,
    gain_size_elasticity,
)


def test_gain_size_profiles_reverse_tail_assumptions():
    gains = np.array([50_000, 500_000, 2_000_000])
    assert gain_size_elasticity(
        gains, "upper_tail_more_responsive"
    ).tolist() == [0.5, 1.0, 1.5]
    assert gain_size_elasticity(
        gains, "upper_tail_less_responsive"
    ).tolist() == [1.5, 1.0, 0.5]
    with pytest.raises(ValueError):
        gain_size_elasticity(gains, "unsupported")


def test_asset_exposure_reconciles():
    root = Path(__file__).resolve().parents[1]
    result = asset_exposure_allocation(
        root / "data" / "hmrc_asset_composition_2022_23.csv",
        model_gains_bn=60,
        static_change_bn=12,
    )
    assert result["component_sum_gbp_millions"] == pytest.approx(81_820)
    assert sum(
        row["hmrc_gains_share_pct"] for row in result["rows"]
    ) == pytest.approx(100)
    assert sum(
        row["static_tax_exposure_allocation_bn"] for row in result["rows"]
    ) == pytest.approx(12)


def test_recapture_uses_only_prior_year_offsets():
    result = cash_recapture_path(
        central_changes_bn=[4, 4, 4],
        static_changes_bn=[10, 10, 10],
        deferral_share=0.5,
        annual_recapture_rate=0.25,
    )
    assert result["rows"][0]["recaptured_bn"] == 0
    assert result["rows"][1]["recaptured_bn"] == pytest.approx(0.75)
    assert result["five_year_adjusted_cash_bn"] > result["five_year_central_bn"]
    with pytest.raises(ValueError):
        cash_recapture_path([4], [10], 1.1, 0.25)
