import json
from pathlib import Path


def test_frozen_results_contract():
    root = Path(__file__).resolve().parents[1]
    result = json.loads((root / "results" / "cgt_results.json").read_text())
    assert len(result["budget"]) == 5
    assert result["validation"]["gains_bn"] > 0
    assert result["sensitivity"][0]["revenue_change_bn"] > result["sensitivity"][2][
        "revenue_change_bn"
    ]

