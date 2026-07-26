"""Run baseline, reform and behavioural-sensitivity simulations."""

import json
import os
from datetime import UTC, datetime
from pathlib import Path

from .metrics import cgt_revenue, government_balance, validation
from .reform import YEARS, equalisation_reform, fiscal_year
from .simulation import DATASET, ensure_datasets, make_policy, run

ROOT = Path(__file__).resolve().parents[1]
DATA_FOLDER = Path(
    os.environ.get(
        "UK_CGT_DATA_FOLDER", ROOT / "data" / "policyengine_datasets"
    )
)
OUTPUT = ROOT / "results" / "cgt_results.json"
ELASTICITIES = (0.0, -0.35, -0.7, -1.4)


def build() -> dict:
    print(f"Loading certified datasets from {DATA_FOLDER}", flush=True)
    datasets = ensure_datasets(YEARS, DATA_FOLDER)
    print("Running annual baselines", flush=True)
    baselines = {
        year: run(datasets[year], simulation_id=f"cgt_paper_baseline_{year}")
        for year in YEARS
    }
    policies = {
        elasticity: make_policy(
            equalisation_reform(elasticity),
            f"cgt_equalisation_e{str(abs(elasticity)).replace('.', '')}",
        )
        for elasticity in ELASTICITIES
    }
    print("Running central annual reforms", flush=True)
    central_reforms = {
        year: run(
            datasets[year],
            policies[-0.7],
            f"cgt_paper_equalisation_e07_{year}",
        )
        for year in YEARS
    }
    print("Running first-year elasticity sensitivities", flush=True)
    first_year_reforms = {
        elasticity: (
            central_reforms[2026]
            if elasticity == -0.7
            else run(
                datasets[2026],
                policies[elasticity],
                "cgt_paper_equalisation_"
                f"e{str(abs(elasticity)).replace('.', '')}_2026",
            )
        )
        for elasticity in ELASTICITIES
    }

    budget = []
    for year in YEARS:
        baseline = baselines[year]
        reform = central_reforms[year]
        budget.append(
            {
                "year": fiscal_year(year),
                "baseline_cgt_bn": cgt_revenue(baseline) / 1e9,
                "reform_cgt_bn": cgt_revenue(reform) / 1e9,
                "cgt_change_bn": (
                    cgt_revenue(reform) - cgt_revenue(baseline)
                )
                / 1e9,
                "government_balance_change_bn": (
                    government_balance(reform) - government_balance(baseline)
                )
                / 1e9,
            }
        )

    sensitivity = [
        {
            "elasticity_mtr": elasticity,
            "revenue_change_bn": (
                cgt_revenue(first_year_reforms[elasticity])
                - cgt_revenue(baselines[2026])
            )
            / 1e9,
        }
        for elasticity in ELASTICITIES
    ]
    if sensitivity[0]["revenue_change_bn"] - sensitivity[2]["revenue_change_bn"] <= 1:
        raise RuntimeError("CGT behavioural response did not activate")

    result = {
        "metadata": {
            "generated": datetime.now(UTC).date().isoformat(),
            "policyengine_uk_version": "2.89.3",
            "policyengine_uk_data_version": "1.56.13",
            "dataset": DATASET,
            "years": list(YEARS),
        },
        "validation": validation(baselines[2026]),
        "budget": budget,
        "sensitivity": sensitivity,
    }
    OUTPUT.parent.mkdir(parents=True, exist_ok=True)
    OUTPUT.write_text(json.dumps(result, indent=2) + "\n")
    print(f"Wrote {OUTPUT}", flush=True)
    return result


def main():
    build()


if __name__ == "__main__":
    main()
