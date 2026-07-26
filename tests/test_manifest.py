import json
from pathlib import Path
from urllib.parse import urlparse


def test_source_manifest():
    root = Path(__file__).resolve().parents[1]
    manifest = json.loads((root / "data" / "source_manifest.json").read_text())
    assert len(manifest["sources"]) >= 6
    assert len({source["id"] for source in manifest["sources"]}) == len(
        manifest["sources"]
    )
    assert all(
        urlparse(source["url"]).scheme == "https" for source in manifest["sources"]
    )

