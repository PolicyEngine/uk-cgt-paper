import json
from pathlib import Path

import matplotlib.pyplot as plt

ROOT = Path(__file__).resolve().parents[1]
RESULTS = json.loads((ROOT / "results" / "cgt_results.json").read_text())
OUT = ROOT / "results" / "figures"
OUT.mkdir(parents=True, exist_ok=True)

plt.rcParams.update({"font.size": 10, "axes.spines.top": False, "axes.spines.right": False})

budget = RESULTS["budget"]
fig, ax = plt.subplots(figsize=(7, 4))
ax.bar(
    [row["year"] for row in budget],
    [row["government_balance_change_bn"] for row in budget],
    color="#2C6496",
)
ax.set_ylabel("£ billion")
ax.set_title("Government balance change under central CGT rate equalisation")
ax.axhline(0, color="black", linewidth=0.8)
fig.tight_layout()
fig.savefig(OUT / "revenue_by_year.png", dpi=200)
plt.close(fig)

sensitivity = RESULTS["sensitivity"]
fig, ax = plt.subplots(figsize=(7, 4))
ax.bar(
    [row["label"] for row in sensitivity],
    [row["revenue_change_bn"] for row in sensitivity],
    color=["#6B7280", "#5A8BB5", "#2C6496"],
)
ax.set_ylabel("2026–27 CGT revenue change (£ billion)")
ax.set_title("Revenue sensitivity to realised-gains response")
ax.axhline(0, color="black", linewidth=0.8)
fig.tight_layout()
fig.savefig(OUT / "elasticity_sensitivity.png", dpi=200)
plt.close(fig)

quintiles = RESULTS["income_quintiles_2026"]
fig, ax = plt.subplots(figsize=(7, 4))
ax.bar(
    [row["group"] for row in quintiles],
    [row["relative_change_pct"] for row in quintiles],
    color="#2C6496",
)
ax.set_ylabel("Relative household net income change (%)")
ax.set_title("Central scenario by baseline income quintile, 2026–27")
ax.axhline(0, color="black", linewidth=0.8)
fig.tight_layout()
fig.savefig(OUT / "income_change_by_quintile.png", dpi=200)
plt.close(fig)
