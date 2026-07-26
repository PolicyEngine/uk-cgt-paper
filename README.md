# Equalising UK capital gains tax and income tax rates

This repository contains a reproducible PolicyEngine UK microsimulation and
paper estimating the first-round fiscal and distributional effects of setting
the main Capital Gains Tax (CGT) rates equal to Income Tax rates.

The central reform changes the basic/higher/additional CGT rates to
20/40/45 per cent from 2026–27, leaves the £3,000 annual exempt amount and
tax base unchanged, and applies a behavioural response to realised gains.
The distinction between this rate-only experiment and comprehensive reforms
that broaden the tax base is central to the paper.

## Versions and data

- PolicyEngine UK: `2.89.3`
- PolicyEngine UK Data: `1.56.13`
- Dataset: Enhanced FRS 2024–25
- Simulation years: 2026–27 to 2030–31

Licensed household microdata and access tokens are never committed. Aggregate
results are committed so figures and the paper can be reproduced without
licensed inputs.

## Reproduce

Use the requested Python 3.13 Conda environment:

```sh
source /Users/janansadeqian/anaconda3/etc/profile.d/conda.sh
conda activate python313
pip install -e ".[simulation,dev]"
python -m uk_cgt_paper.pipeline
python analysis/figures.py
./paper/compile.sh
python -m pytest -q
python -m ruff check .
```

The full simulation requires `HUGGING_FACE_TOKEN` in the environment. The
lightweight tests and figure build do not.

## Interpretation

These are mechanical, partial-equilibrium cash-income estimates. Realised
gains are highly responsive to timing, tax-base design, and the tax rate. The
central behavioural result is therefore a scenario, not a causal forecast.
See the paper for data validation, elasticity conventions, literature,
sensitivity analysis, and comparison with HMRC, OBR, IFS and CenTax evidence.
