"""Build every national paper figure from the pipeline results contract."""

import json
from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np

ROOT = Path(__file__).resolve().parents[1]
RESULTS = json.loads((ROOT / "results" / "cgt_results.json").read_text())
OUT = ROOT / "results" / "figures"
OUT.mkdir(parents=True, exist_ok=True)

plt.rcParams.update(
    {"font.size": 10, "axes.spines.top": False, "axes.spines.right": False}
)
BLUE = "#2C6496"
LIGHT_BLUE = "#75AADB"
GREY = "#6B7280"

budget = RESULTS["budget"]
scale = RESULTS["obr_benchmark"]["receipt_level_ratio"]
years = [row["year"] for row in budget]
central = [row["government_balance_change_bn"] for row in budget]
fig, ax = plt.subplots(figsize=(7, 4))
x = np.arange(len(years))
width = 0.36
ax.bar(x - width / 2, central, width, color=BLUE, label="Model")
ax.bar(
    x + width / 2,
    np.asarray(central) * scale,
    width,
    color=LIGHT_BLUE,
    label="Illustrative receipt-level scaling",
)
ax.set_xticks(x, years)
ax.set_ylabel("£ billion")
ax.set_title("Central retention-response revenue estimates")
ax.legend(frameon=False)
ax.axhline(0, color="black", linewidth=0.8)
fig.tight_layout()
fig.savefig(OUT / "revenue_by_year.png", dpi=200)
plt.close(fig)

decomposition = RESULTS["decomposition_2026"]
static = decomposition["static_cgt_change_bn"]
offset = decomposition["realisation_response_offset_bn"]
central_result = decomposition["behavioural_cgt_change_bn"]
fig, ax = plt.subplots(figsize=(7, 4))
ax.bar([0], [static], color=GREY)
ax.bar([1], [offset], bottom=[static], color=LIGHT_BLUE)
ax.bar([2], [central_result], color=BLUE)
ax.set_xticks(
    [0, 1, 2],
    ["Mechanical", "Realisation-response\noffset", "Central result"],
)
ax.set_ylabel("2026–27 CGT change (£ billion)")
ax.set_title("Mechanical and realisation-response decomposition")
ax.axhline(0, color="black", linewidth=0.8)
fig.tight_layout()
fig.savefig(OUT / "revenue_decomposition.png", dpi=200)
plt.close(fig)

sensitivity = RESULTS["retention_sensitivity_2026"]
fig, ax = plt.subplots(figsize=(7, 4))
ax.bar(
    [str(row["elasticity_retention"]) for row in sensitivity],
    [row["revenue_change_bn"] for row in sensitivity],
    color=[LIGHT_BLUE, BLUE, GREY],
)
ax.set_xlabel("Elasticity with respect to the retention rate")
ax.set_ylabel("2026–27 CGT revenue change (£ billion)")
ax.set_title("Revenue under exact retention-rate responses")
ax.axhline(0, color="black", linewidth=0.8)
fig.tight_layout()
fig.savefig(OUT / "elasticity_sensitivity.png", dpi=200)
plt.close(fig)

incidence = RESULTS["static_incidence_income_deciles_2026"]
fig, ax = plt.subplots(figsize=(7, 4))
ax.bar(
    [row["decile"] for row in incidence],
    [row["average_additional_tax_gbp"] for row in incidence],
    color=BLUE,
)
ax.set_xlabel("Baseline household-income decile")
ax.set_ylabel("Average additional annual tax (£)")
ax.set_title("Mechanical additional CGT by baseline income decile")
ax.axhline(0, color="black", linewidth=0.8)
fig.tight_layout()
fig.savefig(OUT / "static_incidence_by_decile.png", dpi=200)
plt.close(fig)

gains_bands = RESULTS["static_incidence_gains_bands_2026"]
fig, ax = plt.subplots(figsize=(7, 4))
ax.barh(
    [row["band"] for row in gains_bands],
    [row["share_additional_tax_pct"] for row in gains_bands],
    color=BLUE,
)
ax.set_xlabel("Share of mechanical additional CGT (%)")
ax.set_title("Mechanical yield by baseline realised-gains band")
ax.invert_yaxis()
fig.tight_layout()
fig.savefig(OUT / "static_incidence_by_gains_band.png", dpi=200)
plt.close(fig)

asset_rows = RESULTS["asset_exposure_2022_23"]["rows"]
fig, ax = plt.subplots(figsize=(7, 4.5))
asset_labels = [
    row["asset_type"]
    .replace("Agricultural/commercial/industrial ", "Agricultural/commercial/\nindustrial ")
    .replace("Residential land and buildings", "Residential property")
    for row in asset_rows
]
ax.barh(
    asset_labels,
    [row["hmrc_gains_share_pct"] for row in asset_rows],
    color=BLUE,
)
ax.set_xlabel("Share of gains before the Annual Exempt Amount (%)")
ax.set_title("HMRC-reported capital gains by asset type, 2022–23")
ax.invert_yaxis()
fig.tight_layout()
fig.savefig(OUT / "asset_composition.png", dpi=200)
plt.close(fig)

heterogeneous = RESULTS["heterogeneous_sensitivity_2026"]
profile_values = {
    row["profile"]: row["revenue_change_bn"] for row in heterogeneous
}
profile_labels = [
    "Upper tail more\nresponsive",
    "Homogeneous\ncentral",
    "Upper tail less\nresponsive",
]
profile_revenues = [
    profile_values["upper_tail_more_responsive"],
    budget[0]["cgt_change_bn"],
    profile_values["upper_tail_less_responsive"],
]
fig, ax = plt.subplots(figsize=(7, 4))
bars = ax.bar(
    profile_labels,
    profile_revenues,
    color=[LIGHT_BLUE, BLUE, GREY],
)
ax.bar_label(bars, fmt="£%.2fbn", padding=3)
ax.set_ylabel("2026–27 CGT revenue change (£ billion)")
ax.set_title("Revenue under gain-size response profiles")
ax.axhline(0, color="black", linewidth=0.8)
ax.set_ylim(0, max(profile_revenues) * 1.18)
fig.tight_layout()
fig.savefig(OUT / "heterogeneous_sensitivity.png", dpi=200)
plt.close(fig)
