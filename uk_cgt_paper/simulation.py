"""Certified PolicyEngine simulation construction.

The behavioural CGT formula reads an unreformed baseline branch. A first-class
Policy simulation modifier registers that branch before applying parameter
updates; passing a plain reform mapping does not register that branch.
"""

from pathlib import Path

DATASET = "hf://policyengine/policyengine-uk-data/enhanced_frs_2024_25.h5"
EXTRA_VARIABLES = {
    "person": [
        "capital_gains",
        "capital_gains_before_response",
        "capital_gains_tax",
    ],
    "household": [
        "gov_tax",
        "gov_balance",
        "household_net_income",
        "household_income_decile",
        "household_wealth_decile",
    ],
}


def ensure_datasets(years: tuple[int, ...], folder: Path):
    import policyengine as pe

    datasets = pe.uk.ensure_datasets(
        datasets=[DATASET], years=list(years), data_folder=str(folder)
    )
    return {dataset.year: dataset for dataset in datasets.values()}


def make_policy(
    reform: dict,
    name: str,
    response_basis: str = "mtr",
    elasticity_profile: str | None = None,
):
    from policyengine.core.policy import Policy
    from policyengine_core.periods import period

    def modifier(simulation):
        simulation.branches["baseline"] = simulation.baseline
        if response_basis == "retention":
            from .behaviour import retention_change_variable

            simulation.tax_benefit_system.update_variable(
                retention_change_variable()
            )
        elif response_basis != "mtr":
            raise ValueError(f"unknown response basis: {response_basis}")
        if elasticity_profile is not None:
            from .extensions import gain_size_elasticity_variable

            simulation.tax_benefit_system.update_variable(
                gain_size_elasticity_variable(elasticity_profile)
            )
        for path, dated_values in reform.items():
            parameter = simulation.tax_benefit_system.parameters.get_child(path)
            for start, value in dated_values.items():
                parameter.update(value=value, start=period(start))
        return simulation

    return Policy(name=name, simulation_modifier=modifier)


def run(dataset, policy=None, simulation_id: str | None = None):
    import policyengine as pe

    simulation = pe.Simulation(
        **({"id": simulation_id} if simulation_id else {}),
        dataset=dataset,
        tax_benefit_model_version=pe.uk.model,
        policy=policy,
        extra_variables=EXTRA_VARIABLES,
    )
    simulation.ensure()
    return simulation
