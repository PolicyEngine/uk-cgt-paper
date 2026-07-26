"""Build synthetic 2024 Westminster constituency incidence estimates.

The 650 x 52,576 matrix was calibrated by PolicyEngine UK Data against the
original Enhanced FRS 2024-25 household universe. The CGT dataset subsequently
appends 270 synthetic HMRC size-band donor households. Original-household
outcomes are projected with the matrix. Donor outcomes are added using their
retained OA-derived constituency code; the 21 Northern Ireland donors without
an OA code are spread over NI seats in proportion to matrix household mass.

Outputs are model-based synthetic projections, not observed constituency data.
Sampling, calibration, imputation and donor-location uncertainty are not
quantified, so named-seat rankings are descriptive and should not be treated as
precise.
"""

from __future__ import annotations

import json
import os
import sys
from pathlib import Path

import h5py
import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from uk_cgt_paper.geography import (  # noqa: E402
    aggregate_original_households,
    allocate_donors,
    reconcile_to_national,
)

UK_DATA = Path(
    os.environ.get(
        "POLICYENGINE_UK_DATA_STORAGE",
        "/Users/janansadeqian/policyengine-uk-data/policyengine_uk_data/storage",
    )
)
SIM_DATA = Path(
    os.environ.get(
        "UK_CGT_SIMULATION_DATA",
        "/Users/janansadeqian/uk-equalising-cgt/data/policyengine_datasets",
    )
)
BOUNDARIES = Path(
    os.environ.get(
        "UK_CONSTITUENCY_BOUNDARIES",
        "/Users/janansadeqian/energy-price-shock/dashboard/public/data/"
        "uk_constituencies_2024.geojson",
    )
)
INPUT = SIM_DATA / "enhanced_frs_2024_25_year_2026.h5"
BASELINE = SIM_DATA / "enhanced_frs_2024_25_baseline_2026.h5"
REFORM = SIM_DATA / "enhanced_frs_2024_25_burnham_e07_2026.h5"
WEIGHTS = UK_DATA / "parliamentary_constituency_weights.h5"
CONSTITUENCIES = UK_DATA / "constituencies_2024.csv"
OUT = ROOT / "results" / "constituencies"

REGION_NAMES = {
    "EAST_MIDLANDS": "East Midlands",
    "EAST_OF_ENGLAND": "Eastern",
    "LONDON": "London",
    "NORTH_EAST": "North East",
    "NORTH_WEST": "North West",
    "NORTHERN_IRELAND": "Northern Ireland",
    "SCOTLAND": "Scotland",
    "SOUTH_EAST": "South East",
    "SOUTH_WEST": "South West",
    "WALES": "Wales",
    "WEST_MIDLANDS": "West Midlands",
    "YORKSHIRE": "Yorkshire and the Humber",
}


def person_cgt_by_household(person: pd.DataFrame, household_ids: pd.Series) -> np.ndarray:
    totals = person.groupby("household_id", sort=False)["capital_gains_tax"].sum()
    return household_ids.map(totals).fillna(0).to_numpy(float)


def draw_map(table: pd.DataFrame, path: Path) -> None:
    import geopandas as gpd
    import matplotlib.pyplot as plt
    from matplotlib.cm import ScalarMappable
    from matplotlib.colors import Normalize

    boundaries = gpd.read_file(BOUNDARIES)[["GSScode", "geometry"]]
    merged = boundaries.merge(table, left_on="GSScode", right_on="code", how="inner")
    merged = merged.set_crs(27700, allow_override=True)
    values = merged["additional_cgt_per_household"].to_numpy(float)
    high = float(np.nanpercentile(values, 95))
    norm = Normalize(vmin=0, vmax=high)
    cmap = "Blues"

    fig, ax = plt.subplots(figsize=(8.5, 10.5))
    merged.plot(
        column="additional_cgt_per_household",
        cmap=cmap,
        norm=norm,
        ax=ax,
        edgecolor="white",
        linewidth=0.15,
    )
    ax.set_aspect("equal")
    ax.axis("off")
    colorbar = fig.colorbar(
        ScalarMappable(norm=norm, cmap=cmap),
        ax=ax,
        orientation="horizontal",
        fraction=0.035,
        pad=0.01,
        extend="max",
    )
    colorbar.outline.set_visible(False)
    colorbar.set_label("Additional CGT liability per household (£), 2026–27")
    fig.tight_layout()
    fig.savefig(path, dpi=200, bbox_inches="tight")
    plt.close(fig)


def main() -> None:
    for path in (INPUT, BASELINE, REFORM, WEIGHTS, CONSTITUENCIES, BOUNDARIES):
        if not path.exists():
            raise FileNotFoundError(path)

    input_household = pd.read_hdf(INPUT, "household")
    baseline_household = pd.read_hdf(BASELINE, "household")
    reform_household = pd.read_hdf(REFORM, "household")
    baseline_person = pd.read_hdf(BASELINE, "person")
    reform_person = pd.read_hdf(REFORM, "person")
    constituencies = pd.read_csv(CONSTITUENCIES)
    with h5py.File(WEIGHTS) as file:
        weights = np.asarray(file["2025"], dtype=np.float64)

    n_original = weights.shape[1]
    if len(input_household) <= n_original:
        raise RuntimeError("expected appended CGT donor households")
    if not input_household.iloc[n_original:]["household_is_cgt_band_donor"].all():
        raise RuntimeError("households after matrix universe are not all CGT donors")
    for frame in (baseline_household, reform_household):
        if not np.array_equal(
            frame["household_id"].to_numpy(),
            input_household["household_id"].to_numpy(),
        ):
            raise RuntimeError("input and output household order differs")

    base_cgt = person_cgt_by_household(
        baseline_person, baseline_household["household_id"]
    )
    reform_cgt = person_cgt_by_household(
        reform_person, reform_household["household_id"]
    )
    delta_cgt = reform_cgt - base_cgt
    delta_income = (
        reform_household["household_net_income"]
        - baseline_household["household_net_income"]
    ).to_numpy(float)
    constituency_households = weights.sum(axis=1)

    original_cgt = aggregate_original_households(weights, delta_cgt[:n_original])
    original_income = aggregate_original_households(
        weights, delta_income[:n_original]
    )
    national_weights = input_household["household_weight"].to_numpy(float)
    original_cgt, cgt_reconciliation_factor = reconcile_to_national(
        original_cgt,
        float(np.dot(national_weights[:n_original], delta_cgt[:n_original])),
    )
    original_income, income_reconciliation_factor = reconcile_to_national(
        original_income,
        float(np.dot(national_weights[:n_original], delta_income[:n_original])),
    )

    donor = input_household.iloc[n_original:].copy()
    donor_regions = donor["region"].astype(str).map(REGION_NAMES)
    donor_weights = donor["household_weight"].to_numpy(float)
    donor_cgt = allocate_donors(
        constituencies["code"],
        constituencies["region"],
        constituency_households,
        donor["constituency_code_oa"].astype(str),
        donor_regions,
        donor_weights,
        delta_cgt[n_original:],
    )
    donor_income = allocate_donors(
        constituencies["code"],
        constituencies["region"],
        constituency_households,
        donor["constituency_code_oa"].astype(str),
        donor_regions,
        donor_weights,
        delta_income[n_original:],
    )
    donor_households = allocate_donors(
        constituencies["code"],
        constituencies["region"],
        constituency_households,
        donor["constituency_code_oa"].astype(str),
        donor_regions,
        donor_weights,
        np.ones(len(donor)),
    )

    denominator = constituency_households + donor_households
    table = constituencies[["code", "name", "region", "country"]].copy()
    table["additional_cgt_m"] = (original_cgt + donor_cgt) / 1e6
    table["additional_cgt_per_household"] = (
        original_cgt + donor_cgt
    ) / denominator
    table["net_income_change_per_household"] = (
        original_income + donor_income
    ) / denominator
    table["households"] = denominator
    table["donor_revenue_share_pct"] = np.divide(
        100 * donor_cgt,
        original_cgt + donor_cgt,
        out=np.zeros_like(donor_cgt),
        where=(original_cgt + donor_cgt) != 0,
    )
    table["interpretation"] = "synthetic projection; local uncertainty not quantified"
    table = table.sort_values("additional_cgt_per_household", ascending=False)

    OUT.mkdir(parents=True, exist_ok=True)
    table.to_csv(OUT / "constituency_incidence.csv", index=False)
    region = (
        table.assign(
            net_income_change_total=(
                table["net_income_change_per_household"] * table["households"]
            )
        )
        .groupby("region", as_index=False)
        .agg(
            seats=("code", "size"),
            additional_cgt_m=("additional_cgt_m", "sum"),
            households=("households", "sum"),
            net_income_change_total=("net_income_change_total", "sum"),
        )
    )
    region["additional_cgt_per_household"] = (
        1e6 * region["additional_cgt_m"] / region["households"]
    )
    region["net_income_change_per_household"] = (
        region["net_income_change_total"] / region["households"]
    )
    region.drop(columns="net_income_change_total").sort_values(
        "additional_cgt_per_household", ascending=False
    ).to_csv(OUT / "region_summary.csv", index=False)
    draw_map(table, OUT / "additional_cgt_map.png")

    matrix_total = float((original_cgt + donor_cgt).sum())
    simulation_total = float(np.dot(national_weights, delta_cgt))
    notes = {
        "geography": "2024 Westminster constituencies (650 seats)",
        "matrix_year": 2025,
        "matrix_shape": list(weights.shape),
        "original_households": n_original,
        "cgt_donors": len(donor),
        "donors_with_oa_constituency_code": int(
            donor["constituency_code_oa"].astype(str).ne("").sum()
        ),
        "donors_without_code": int(
            donor["constituency_code_oa"].astype(str).eq("").sum()
        ),
        "missing_donor_rule": (
            "allocate within region/country in proportion to calibrated "
            "constituency household mass"
        ),
        "original_cgt_national_reconciliation_factor": cgt_reconciliation_factor,
        "original_income_national_reconciliation_factor": (
            income_reconciliation_factor
        ),
        "national_reconciliation_rule": (
            "preserve matrix-implied constituency shares for original "
            "households, benchmark each outcome to its national simulation "
            "aggregate, then add donor totals exactly"
        ),
        "matrix_projection_revenue_bn": matrix_total / 1e9,
        "national_simulation_revenue_bn": simulation_total / 1e9,
        "reconciliation_difference_pct": (
            100 * (matrix_total - simulation_total) / simulation_total
        ),
        "constituencies_with_negative_cgt_change": int(
            table["additional_cgt_m"].lt(0).sum()
        ),
        "constituencies_donor_majority": int(
            table["donor_revenue_share_pct"].gt(50).sum()
        ),
        "top_10_constituency_revenue_share_pct": float(
            100
            * table.nlargest(10, "additional_cgt_m")["additional_cgt_m"].sum()
            / table["additional_cgt_m"].sum()
        ),
        "top_50_constituency_revenue_share_pct": float(
            100
            * table.nlargest(50, "additional_cgt_m")["additional_cgt_m"].sum()
            / table["additional_cgt_m"].sum()
        ),
        "interpretation": (
            "Synthetic small-area projection. Not observed local tax data; "
            "sampling, calibration, gains-imputation and donor-location "
            "uncertainty are not quantified."
        ),
    }
    (OUT / "methodology.json").write_text(json.dumps(notes, indent=2) + "\n")
    print(json.dumps(notes, indent=2))
    print(
        table.head(10)[
            ["name", "additional_cgt_per_household", "additional_cgt_m"]
        ].to_string(index=False)
    )


if __name__ == "__main__":
    main()
