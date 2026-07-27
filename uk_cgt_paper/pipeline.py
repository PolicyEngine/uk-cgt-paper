"""Run all simulations and write the paper's sole results contract."""

import importlib.metadata
import json
import os
from datetime import UTC, datetime
from pathlib import Path

from .extensions import (
    GAIN_SIZE_PROFILES,
    asset_exposure_allocation,
    cash_recapture_path,
)
from .metrics import (
    cgt_revenue,
    fiscal_decomposition,
    government_balance,
    obr_benchmark,
    static_incidence_by_gains_band,
    static_incidence_by_income_decile,
    validation,
)
from .reform import (
    YEARS,
    equalisation_reform,
    equalisation_retention_reform,
    fiscal_year,
)
from .simulation import DATASET, ensure_datasets, make_policy, run

ROOT = Path(__file__).resolve().parents[1]
DATA_FOLDER = Path(
    os.environ.get(
        "UK_CGT_DATA_FOLDER", ROOT / "data" / "policyengine_datasets"
    )
)
OUTPUT = ROOT / "results" / "cgt_results.json"
ASSET_COMPOSITION = ROOT / "data" / "hmrc_asset_composition_2022_23.csv"
RETENTION_ELASTICITIES = (0.5, 1.0, 2.0)
MTR_ELASTICITIES = (0.0, -0.35, -0.7, -1.4)
RUN_TAG = "pe4223_uk2892"


def _policy(elasticity: float, basis: str, profile: str | None = None):
    if basis == "retention":
        reform = equalisation_retention_reform(elasticity)
        tag = f"retention_e{elasticity:.2f}".replace(".", "")
    else:
        reform = equalisation_reform(elasticity)
        tag = f"mtr_e{abs(elasticity):.2f}".replace(".", "")
    if profile is not None:
        tag = f"{tag}_{profile}"
    return (
        make_policy(
            reform,
            tag,
            response_basis=basis,
            elasticity_profile=profile,
        ),
        tag,
    )


def _budget_rows(baselines: dict, reforms: dict) -> list[dict]:
    rows = []
    for year in YEARS:
        baseline = baselines[year]
        reform = reforms[year]
        base_cgt = cgt_revenue(baseline)
        reform_cgt = cgt_revenue(reform)
        rows.append(
            {
                "year": fiscal_year(year),
                "baseline_cgt_bn": base_cgt / 1e9,
                "reform_cgt_bn": reform_cgt / 1e9,
                "cgt_change_bn": (reform_cgt - base_cgt) / 1e9,
                "government_balance_change_bn": (
                    government_balance(reform) - government_balance(baseline)
                )
                / 1e9,
            }
        )
    return rows


def build() -> dict:
    print(f"Loading certified datasets from {DATA_FOLDER}", flush=True)
    datasets = ensure_datasets(YEARS, DATA_FOLDER)
    baselines = {
        year: run(datasets[year], simulation_id=f"cgt_paper_baseline_{year}")
        for year in YEARS
    }

    central_policy, central_tag = _policy(1.0, "retention")
    central_reforms = {
        year: run(
            datasets[year],
            central_policy,
            f"cgt_paper_{RUN_TAG}_{central_tag}_{year}",
        )
        for year in YEARS
    }
    static_policy, static_tag = _policy(0.0, "mtr")
    static_reforms = {
        year: run(
            datasets[year],
            static_policy,
            f"cgt_paper_{RUN_TAG}_{static_tag}_{year}",
        )
        for year in YEARS
    }
    static = static_reforms[2026]

    retention_sensitivity = []
    for elasticity in RETENTION_ELASTICITIES:
        if elasticity == 1.0:
            reform = central_reforms[2026]
        else:
            policy, tag = _policy(elasticity, "retention")
            reform = run(
                datasets[2026],
                policy,
                f"cgt_paper_{RUN_TAG}_{tag}_2026",
            )
        retention_sensitivity.append(
            {
                "elasticity_retention": elasticity,
                "revenue_change_bn": (
                    cgt_revenue(reform) - cgt_revenue(baselines[2026])
                )
                / 1e9,
            }
        )

    mtr_sensitivity = []
    for elasticity in MTR_ELASTICITIES:
        if elasticity == 0:
            reform = static
        else:
            policy, tag = _policy(elasticity, "mtr")
            reform = run(
                datasets[2026],
                policy,
                f"cgt_paper_{RUN_TAG}_{tag}_2026",
            )
        mtr_sensitivity.append(
            {
                "elasticity_mtr": elasticity,
                "revenue_change_bn": (
                    cgt_revenue(reform) - cgt_revenue(baselines[2026])
                )
                / 1e9,
            }
        )

    budget = _budget_rows(baselines, central_reforms)
    static_budget = _budget_rows(baselines, static_reforms)
    decomposition = fiscal_decomposition(
        baselines[2026], static, central_reforms[2026]
    )
    if decomposition["static_cgt_change_bn"] <= budget[0]["cgt_change_bn"]:
        raise RuntimeError("behavioural response did not reduce the static yield")

    heterogeneous_sensitivity = []
    for profile in GAIN_SIZE_PROFILES:
        policy, tag = _policy(1.0, "retention", profile)
        reform = run(
            datasets[2026],
            policy,
            f"cgt_paper_{RUN_TAG}_{tag}_2026",
        )
        heterogeneous_sensitivity.append(
            {
                "profile": profile,
                "elasticities_by_gain_band": {
                    "at_or_below_100k": GAIN_SIZE_PROFILES[profile][0],
                    "100k_to_1m": GAIN_SIZE_PROFILES[profile][1],
                    "over_1m": GAIN_SIZE_PROFILES[profile][2],
                },
                "revenue_change_bn": (
                    cgt_revenue(reform) - cgt_revenue(baselines[2026])
                )
                / 1e9,
            }
        )

    central_path = [row["cgt_change_bn"] for row in budget]
    static_path = [row["cgt_change_bn"] for row in static_budget]
    recapture_scenarios = [
        {
            "scenario": "partial_slow_recapture",
            **cash_recapture_path(central_path, static_path, 0.5, 0.25),
        },
        {
            "scenario": "full_fast_recapture",
            **cash_recapture_path(central_path, static_path, 1.0, 0.5),
        },
    ]
    result_validation = validation(baselines[2026])

    result = {
        "metadata": {
            "generated": datetime.now(UTC).date().isoformat(),
            "policyengine_version": importlib.metadata.version("policyengine"),
            "policyengine_uk_version": importlib.metadata.version(
                "policyengine-uk"
            ),
            "policyengine_uk_data_version": "1.56.13",
            "dataset": DATASET,
            "years": list(YEARS),
            "principal_response_basis": "retention rate",
            "principal_retention_elasticity": 1.0,
            "policy_schedule": (
                "20/40/45, matching the 2026-27 UK-wide savings-income "
                "schedule; held fixed as an illustrative schedule thereafter"
            ),
        },
        "validation": result_validation,
        "budget": budget,
        "static_budget": static_budget,
        "decomposition_2026": decomposition,
        "retention_sensitivity_2026": retention_sensitivity,
        "mtr_sensitivity_2026": mtr_sensitivity,
        "heterogeneous_sensitivity_2026": heterogeneous_sensitivity,
        "static_incidence_income_deciles_2026": (
            static_incidence_by_income_decile(baselines[2026], static)
        ),
        "static_incidence_gains_bands_2026": (
            static_incidence_by_gains_band(baselines[2026], static)
        ),
        "obr_benchmark": obr_benchmark(
            budget[0]["baseline_cgt_bn"], budget[0]["cgt_change_bn"]
        ),
        "asset_exposure_2022_23": asset_exposure_allocation(
            ASSET_COMPOSITION,
            result_validation["gains_bn"],
            decomposition["static_cgt_change_bn"],
        ),
        "recapture_scenarios": recapture_scenarios,
    }
    OUTPUT.parent.mkdir(parents=True, exist_ok=True)
    OUTPUT.write_text(json.dumps(result, indent=2) + "\n")
    print(f"Wrote {OUTPUT}", flush=True)
    return result


def main():
    build()


if __name__ == "__main__":
    main()
