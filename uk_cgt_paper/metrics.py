"""Weighted aggregate metrics from PolicyEngine output datasets."""

AEA = 3_000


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

