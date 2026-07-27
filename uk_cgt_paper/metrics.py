"""Weighted aggregate and distributional metrics from PolicyEngine outputs."""

import numpy as np

AEA = 3_000
OBR_CGT_2026_27_BN = 19.8


def cgt_revenue(simulation) -> float:
    return float(simulation.output_dataset.data.person["capital_gains_tax"].sum())


def government_balance(simulation) -> float:
    return float(simulation.output_dataset.data.household["gov_balance"].sum())


def validation(simulation) -> dict:
    person = simulation.output_dataset.data.person
    payer_gains = person["capital_gains"][person["capital_gains"] > AEA]
    total = float(payer_gains.sum())
    return {
        "taxpayers": float(payer_gains.count()),
        "gains_bn": total / 1e9,
        "mean_gain": float(payer_gains.mean()),
        "median_gain": float(payer_gains.median()),
        "share_gains_over_1m_pct": (
            100 * float(payer_gains[payer_gains >= 1e6].sum()) / total
        ),
        "baseline_cgt_bn": cgt_revenue(simulation) / 1e9,
    }


def fiscal_decomposition(baseline, static, behavioural) -> dict:
    """Separate the mechanical score from realisation-related changes."""
    base_person = baseline.output_dataset.data.person
    static_person = static.output_dataset.data.person
    behavioural_person = behavioural.output_dataset.data.person
    base_cgt = float(base_person["capital_gains_tax"].sum())
    static_cgt = float(static_person["capital_gains_tax"].sum())
    behavioural_cgt = float(behavioural_person["capital_gains_tax"].sum())
    base_gains = float(base_person["capital_gains"].sum())
    behavioural_gains = float(behavioural_person["capital_gains"].sum())
    return {
        "static_cgt_change_bn": (static_cgt - base_cgt) / 1e9,
        "behavioural_cgt_change_bn": (behavioural_cgt - base_cgt) / 1e9,
        "realisation_response_offset_bn": (behavioural_cgt - static_cgt) / 1e9,
        "realised_gains_change_bn": (behavioural_gains - base_gains) / 1e9,
    }


def static_incidence_by_income_decile(baseline, static) -> list[dict]:
    """Mechanical additional tax by baseline household-income decile."""
    base = baseline.output_dataset.data.household
    reform = static.output_dataset.data.household
    decile = base["household_income_decile"].values.astype(int)
    burden = base["household_net_income"] - reform["household_net_income"]
    base_income = base["household_net_income"]
    rows = []
    for value in range(1, 11):
        selected = decile == value
        selected_burden = burden[selected]
        rows.append(
            {
                "decile": value,
                "average_additional_tax_gbp": float(selected_burden.mean()),
                "additional_tax_m": float(selected_burden.sum() / 1e6),
                "relative_to_income_pct": float(
                    100 * selected_burden.sum() / base_income[selected].sum()
                ),
            }
        )
    return rows


def static_incidence_by_gains_band(baseline, static) -> list[dict]:
    """Mechanical CGT increment by baseline realised-gains band."""
    base = baseline.output_dataset.data.person
    reform = static.output_dataset.data.person
    gains = base["capital_gains"]
    burden = reform["capital_gains_tax"] - base["capital_gains_tax"]
    edges = (-np.inf, AEA, 50_000, 100_000, 500_000, 1_000_000, np.inf)
    labels = (
        "At or below AEA",
        "£3,001–£50,000",
        "£50,001–£100,000",
        "£100,001–£500,000",
        "£500,001–£1 million",
        "Over £1 million",
    )
    values = gains.values
    rows = []
    total = float(burden.sum())
    for low, high, label in zip(edges[:-1], edges[1:], labels):
        selected = (values > low) & (values <= high)
        amount = float(burden[selected].sum())
        rows.append(
            {
                "band": label,
                "people": float(gains[selected].count()),
                "additional_tax_bn": amount / 1e9,
                "share_additional_tax_pct": 100 * amount / total,
            }
        )
    return rows


def obr_benchmark(model_baseline_bn: float, model_change_bn: float) -> dict:
    """Illustrative receipt scaling to the same-year OBR forecast level."""
    factor = OBR_CGT_2026_27_BN / model_baseline_bn
    return {
        "obr_cgt_2026_27_bn": OBR_CGT_2026_27_BN,
        "model_cgt_2026_27_bn": model_baseline_bn,
        "receipt_level_ratio": factor,
        "illustrative_scaled_change_bn": factor * model_change_bn,
        "note": (
            "Level scaling only; modelling concepts differ and this is not "
            "an OBR policy costing."
        ),
    }
