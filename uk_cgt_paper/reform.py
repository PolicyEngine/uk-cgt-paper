"""Policy specification and elasticity-convention helpers."""

YEARS = (2026, 2027, 2028, 2029, 2030)
PERIOD = "2026-01-01"
CENTRAL_MTR_ELASTICITY = -0.7
CENTRAL_RETENTION_ELASTICITY = 1.0
RATES = {"basic_rate": 0.20, "higher_rate": 0.40, "additional_rate": 0.45}


def equalisation_reform(elasticity: float = CENTRAL_MTR_ELASTICITY) -> dict:
    """Return the rate-only CGT reform as PolicyEngine parameter updates."""
    return {
        "gov.hmrc.cgt.basic_rate": {PERIOD: RATES["basic_rate"]},
        "gov.hmrc.cgt.higher_rate": {PERIOD: RATES["higher_rate"]},
        "gov.hmrc.cgt.additional_rate": {PERIOD: RATES["additional_rate"]},
        "gov.simulation.capital_gains_responses.elasticity": {
            PERIOD: float(elasticity)
        },
    }


def equalisation_retention_reform(
    elasticity: float = CENTRAL_RETENTION_ELASTICITY,
) -> dict:
    """Return rate alignment with an exact dlog(G)/dlog(1-t) response."""
    if elasticity < 0:
        raise ValueError("retention elasticity must be non-negative")
    return equalisation_reform(float(elasticity))


def retention_to_mtr_elasticity(
    retention_elasticity: float, tax_rate: float
) -> float:
    """Convert dlog(gains)/dlog(1-t) to dlog(gains)/dlog(t)."""
    if retention_elasticity < 0:
        raise ValueError("retention elasticity must be non-negative")
    if not 0 <= tax_rate < 1:
        raise ValueError("tax rate must be in [0, 1)")
    return -retention_elasticity * tax_rate / (1 - tax_rate)


def fiscal_year(year: int) -> str:
    return f"{year}-{str(year + 1)[-2:]}"
