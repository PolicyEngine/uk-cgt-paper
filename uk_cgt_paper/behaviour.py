"""Alternative exact retention-rate behavioural response for capital gains."""

import numpy as np


def retention_response_factor(
    baseline_mtr, reform_mtr, elasticity: float, minimum_retention: float = 0.001
):
    """Return the exact finite-change factor for realised gains."""
    baseline_retention = np.maximum(1 - baseline_mtr, minimum_retention)
    reform_retention = np.maximum(1 - reform_mtr, minimum_retention)
    log_change = np.log(reform_retention) - np.log(baseline_retention)
    return np.exp(elasticity * log_change)


def retention_change_variable():
    """Return a PolicyEngine variable measuring dlog(1 - CGT MTR).

    Imports are deferred so the lightweight package and tests do not require
    the simulation dependencies.
    """
    from policyengine_core.simulations import Simulation
    from policyengine_uk.model_api import (
        Person,
        Variable,
        YEAR,
        np,
    )

    class relative_capital_gains_mtr_change(Variable):
        value_type = float
        entity = Person
        label = "log change in the share of capital gains retained"
        unit = "/1"
        definition_period = YEAR

        def formula(person, period, parameters):
            simulation: Simulation = person.simulation
            baseline_branch = simulation.get_branch("baseline").get_branch(
                "baseline_cgr_measurement"
            )
            gains = person("capital_gains_before_response", period)
            baseline_branch.set_input("capital_gains_before_response", period, gains)
            baseline_person = baseline_branch.populations["person"]
            baseline_branch.tax_benefit_system.neutralize_variable(
                "capital_gains_behavioural_response"
            )
            baseline_mtr = baseline_person(
                "marginal_tax_rate_on_capital_gains", period
            )
            del simulation.branches["baseline"].branches[
                "baseline_cgr_measurement"
            ]

            measurement_branch = simulation.get_branch("cgr_measurement")
            measurement_branch.tax_benefit_system.neutralize_variable(
                "capital_gains_behavioural_response"
            )
            measurement_branch.set_input(
                "capital_gains_before_response", period, gains
            )
            measurement_person = measurement_branch.populations["person"]
            reform_mtr = measurement_person(
                "marginal_tax_rate_on_capital_gains", period
            )
            del simulation.branches["cgr_measurement"]

            factor = retention_response_factor(
                baseline_mtr, reform_mtr, elasticity=1.0
            )
            return np.log(factor)

    return relative_capital_gains_mtr_change
