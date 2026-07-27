# Taxing Gains Like Income: Evidence from UK Microsimulation

This repository contains a reproducible PolicyEngine UK microsimulation and
paper estimating the first-round fiscal and distributional effects of setting
the main Capital Gains Tax (CGT) rates equal to Income Tax rates.

The central reform changes the basic/higher/additional CGT rates to
20/40/45 per cent from 2026–27, leaves the £3,000 annual exempt amount and
tax base unchanged, and applies an exact net-of-tax retention-rate response
with elasticity 1.0 to realised gains. Retention elasticities 0.5 and 2.0
bound the central sensitivity range; marginal-tax-rate elasticities are
reported only as an auxiliary comparison.
The distinction between this rate-only experiment and comprehensive reforms
that broaden the tax base is central to the paper.
The robustness suite also varies responsiveness by gain size, benchmarks
asset exposure against HMRC Table 7, and reports explicit stock-flow
recapture scenarios. These extensions diagnose omitted channels; they do not
turn public household data into an asset-level CGT administrative record.

## Versions and data

- PolicyEngine bundle: `4.22.3`
- PolicyEngine UK (certified bundle version): `2.89.2`
- PolicyEngine UK Data: `1.56.13`
- Dataset: Enhanced FRS 2024–25
- Simulation years: 2026–27 to 2030–31

Licensed household microdata and access tokens are never committed. Aggregate
results are committed so figures and the paper can be reproduced without
licensed inputs. `python -m uk_cgt_paper.pipeline` is the sole writer of the
aggregate results contract used by tests, charts and the manuscript.

## Reproduce

Use the requested Python 3.13 Conda environment:

```sh
source /Users/janansadeqian/anaconda3/etc/profile.d/conda.sh
conda activate python313
pip install -e ".[simulation,geo,dev]"
python -m uk_cgt_paper.pipeline
python analysis/figures.py
python analysis/constituencies.py
./paper/compile.sh
python -m pytest -q
python -m ruff check .
```

The full simulation requires `HUGGING_FACE_TOKEN` in the environment. The
lightweight tests and figure build do not.

The constituency build additionally requires the 2025 PolicyEngine UK Data
constituency-weight matrix, the cached 2026 baseline and central-reform
microdata outputs, and 2024 Westminster boundary geometry. Paths can be
overridden with `POLICYENGINE_UK_DATA_STORAGE`, `UK_CGT_SIMULATION_DATA`, and
`UK_CONSTITUENCY_BOUNDARIES`. Its CSV and map are synthetic small-area
projections. They are benchmarked to the national model but do not have
quantified local uncertainty.

## Interpretation

These are mechanical, partial-equilibrium cash-income estimates. Realised
gains are highly responsive to timing, tax-base design, and the tax rate. The
central behavioural result is therefore a scenario, not a causal forecast.
See the paper for data validation, elasticity conventions, literature,
sensitivity analysis, and comparison with HMRC, OBR, IFS and CenTax evidence.
Exit charges, treatment at death, investment allowances and loss relief are
not scored because the available microdata lack taxpayer-level basis,
acquisition, disposal and residence histories.
