"""Evidence-supported extensions to the core rate-only microsimulation."""

from __future__ import annotations

import csv
from pathlib import Path

import numpy as np

ASSET_SOURCE_TOTAL_GAINS_M = 81_821
ASSET_SOURCE_URL = (
    "https://assets.publishing.service.gov.uk/media/"
    "6878ac957ea209168636386f/"
    "Table_7_2025_Statistics_by_asset_type_in_the_2022_to_2023_tax_year.ods"
)

GAIN_SIZE_PROFILES = {
    "upper_tail_more_responsive": (0.5, 1.0, 1.5),
    "upper_tail_less_responsive": (1.5, 1.0, 0.5),
}


def gain_size_elasticity(gains, profile: str):
    """Return a scenario elasticity by realised-gain size.

    Bands are at or below £100,000, £100,001--£1 million, and over £1
    million. Profiles reverse the lower- and upper-tail elasticities while
    keeping the middle band at the central value of one.
    """
    if profile not in GAIN_SIZE_PROFILES:
        raise ValueError(f"unknown gain-size profile: {profile}")
    low, middle, high = GAIN_SIZE_PROFILES[profile]
    values = np.asarray(gains)
    return np.select(
        [values <= 100_000, values <= 1_000_000],
        [low, middle],
        default=high,
    )


def gain_size_elasticity_variable(profile: str):
    """Return a PolicyEngine capital-gains elasticity variable."""
    from policyengine_uk.model_api import Person, Variable, YEAR

    class capital_gains_elasticity(Variable):
        value_type = float
        entity = Person
        label = f"retention-rate elasticity: {profile}"
        unit = "/1"
        definition_period = YEAR

        def formula(person, period, parameters):
            gains = person("capital_gains_before_response", period)
            return gain_size_elasticity(gains, profile)

    return capital_gains_elasticity


def asset_exposure_allocation(
    csv_path: Path, model_gains_bn: float, static_change_bn: float
) -> dict:
    """Allocate model gains and static exposure using HMRC asset shares.

    This is an aggregate exposure decomposition, not an asset-level
    microsimulation. Tax exposure is assumed proportional to gains because
    the public table does not identify taxpayers jointly by asset and tax
    bracket.
    """
    with csv_path.open(newline="") as stream:
        source_rows = list(csv.DictReader(stream))
    rows = []
    source_sum = sum(float(row["gains_gbp_millions"]) for row in source_rows)
    if abs(source_sum - ASSET_SOURCE_TOTAL_GAINS_M) > 2:
        raise ValueError("HMRC asset gains do not reconcile to the published total")
    for row in source_rows:
        share = float(row["gains_gbp_millions"]) / source_sum
        rows.append(
            {
                "asset_type": row["asset_type"],
                "asset_group": row["asset_group"],
                "hmrc_gains_gbp_millions": float(row["gains_gbp_millions"]),
                "hmrc_gains_share_pct": 100 * share,
                "model_gains_allocation_bn": model_gains_bn * share,
                "static_tax_exposure_allocation_bn": static_change_bn * share,
            }
        )
    return {
        "source_year": "2022-23",
        "source_url": ASSET_SOURCE_URL,
        "source_total_gains_gbp_millions": ASSET_SOURCE_TOTAL_GAINS_M,
        "component_sum_gbp_millions": source_sum,
        "allocation_assumption": (
            "Model gains and static tax exposure are allocated in proportion "
            "to HMRC gains; this is not an asset-level liability estimate."
        ),
        "rows": rows,
    }


def cash_recapture_path(
    central_changes_bn: list[float],
    static_changes_bn: list[float],
    deferral_share: float,
    annual_recapture_rate: float,
) -> dict:
    """Track possible later recovery of the behavioural revenue offset.

    Only prior-year recoverable offsets can be recaptured. The exercise does
    not change the principal score and does not estimate either parameter.
    """
    if len(central_changes_bn) != len(static_changes_bn):
        raise ValueError("central and static paths must have equal lengths")
    if not 0 <= deferral_share <= 1:
        raise ValueError("deferral_share must be in [0, 1]")
    if not 0 <= annual_recapture_rate <= 1:
        raise ValueError("annual_recapture_rate must be in [0, 1]")

    stock = 0.0
    rows = []
    for central, static in zip(central_changes_bn, static_changes_bn):
        opening = stock
        recaptured = opening * annual_recapture_rate
        offset = max(static - central, 0)
        new_recoverable = offset * deferral_share
        stock = opening - recaptured + new_recoverable
        rows.append(
            {
                "central_change_bn": central,
                "static_change_bn": static,
                "opening_recoverable_stock_bn": opening,
                "new_recoverable_offset_bn": new_recoverable,
                "recaptured_bn": recaptured,
                "adjusted_cash_change_bn": central + recaptured,
                "closing_recoverable_stock_bn": stock,
            }
        )
    return {
        "deferral_share": deferral_share,
        "annual_recapture_rate": annual_recapture_rate,
        "five_year_central_bn": sum(central_changes_bn),
        "five_year_adjusted_cash_bn": sum(
            row["adjusted_cash_change_bn"] for row in rows
        ),
        "closing_recoverable_stock_bn": stock,
        "rows": rows,
    }
