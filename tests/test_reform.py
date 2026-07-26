import pytest

from uk_cgt_paper.reform import (
    equalisation_reform,
    fiscal_year,
    retention_to_mtr_elasticity,
)


def test_reform_rates_and_elasticity():
    reform = equalisation_reform(-0.7)
    assert reform["gov.hmrc.cgt.basic_rate"]["2026-01-01"] == 0.20
    assert reform["gov.hmrc.cgt.higher_rate"]["2026-01-01"] == 0.40
    assert reform["gov.hmrc.cgt.additional_rate"]["2026-01-01"] == 0.45
    assert reform["gov.simulation.capital_gains_responses.elasticity"][
        "2026-01-01"
    ] == -0.7


def test_elasticity_conversion():
    assert retention_to_mtr_elasticity(1, 0.4) == pytest.approx(-2 / 3)
    with pytest.raises(ValueError):
        retention_to_mtr_elasticity(1, 1)


def test_fiscal_year():
    assert fiscal_year(2026) == "2026-27"

