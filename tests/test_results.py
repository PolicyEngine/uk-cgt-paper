import json
from pathlib import Path

import pytest


def _results():
    root = Path(__file__).resolve().parents[1]
    return json.loads((root / "results" / "cgt_results.json").read_text())


def test_results_contract_and_versions():
    result = _results()
    assert result["metadata"]["policyengine_version"] == "4.22.3"
    assert result["metadata"]["policyengine_uk_version"] == "2.89.2"
    assert result["metadata"]["principal_response_basis"] == "retention rate"
    assert len(result["budget"]) == 5
    assert len(result["retention_sensitivity_2026"]) == 3
    assert len(result["mtr_sensitivity_2026"]) == 4
    assert len(result["heterogeneous_sensitivity_2026"]) == 2
    assert len(result["static_incidence_income_deciles_2026"]) == 10
    assert len(result["static_incidence_gains_bands_2026"]) == 6
    assert len(result["asset_exposure_2022_23"]["rows"]) == 6
    assert len(result["recapture_scenarios"]) == 2


def test_headline_calculations_reconcile():
    result = _results()
    budget = result["budget"]
    for row in budget:
        assert row["cgt_change_bn"] == pytest.approx(
            row["reform_cgt_bn"] - row["baseline_cgt_bn"]
        )
        assert row["government_balance_change_bn"] == pytest.approx(
            row["cgt_change_bn"], abs=1e-4
        )
    decomposition = result["decomposition_2026"]
    assert decomposition["behavioural_cgt_change_bn"] == pytest.approx(
        budget[0]["cgt_change_bn"]
    )
    assert (
        decomposition["static_cgt_change_bn"]
        + decomposition["realisation_response_offset_bn"]
        == pytest.approx(decomposition["behavioural_cgt_change_bn"])
    )
    benchmark = result["obr_benchmark"]
    assert benchmark["obr_cgt_2026_27_bn"] == pytest.approx(19.8)
    assert benchmark["illustrative_scaled_change_bn"] == pytest.approx(
        benchmark["receipt_level_ratio"] * budget[0]["cgt_change_bn"]
    )


def test_sensitivity_ordering_and_distribution_totals():
    result = _results()
    retention = result["retention_sensitivity_2026"]
    assert [row["elasticity_retention"] for row in retention] == [0.5, 1.0, 2.0]
    assert retention[0]["revenue_change_bn"] > retention[1]["revenue_change_bn"]
    assert retention[1]["revenue_change_bn"] > retention[2]["revenue_change_bn"]
    gains_bands = result["static_incidence_gains_bands_2026"]
    assert sum(row["share_additional_tax_pct"] for row in gains_bands) == pytest.approx(
        100
    )
    assets = result["asset_exposure_2022_23"]["rows"]
    assert sum(row["hmrc_gains_share_pct"] for row in assets) == pytest.approx(100)
    assert sum(
        row["static_tax_exposure_allocation_bn"] for row in assets
    ) == pytest.approx(result["decomposition_2026"]["static_cgt_change_bn"])
    for scenario in result["recapture_scenarios"]:
        assert scenario["rows"][0]["recaptured_bn"] == 0
        assert scenario["five_year_adjusted_cash_bn"] >= scenario[
            "five_year_central_bn"
        ]
