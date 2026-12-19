import hashlib
import json
from pathlib import Path


def flatten(t):
    if "leaf_value" in t:
        return t["leaf_value"]
    return [
        t["split_feature"],
        t["threshold"],
        flatten(t["left_child"]),
        flatten(t["right_child"]),
    ]


def export(heads, metrics, lr, gold):
    p = Path("models/cascade-v1")
    data = json.dumps(heads, separators=(",", ":")).encode()
    assert len(data) < 500000
    (p / "model.json").write_bytes(data)
    (p / "card.json").write_text(
        json.dumps(
            {
                "heads": metrics,
                "bytes": len(data),
                "sha256": hashlib.sha256(data).hexdigest(),
                "rows": 60000,
                "features": 24,
                "trees": 200,
                "depth": 4,
            },
            indent=2,
        )
    )
    (p / "lr_fallback.json").write_text(json.dumps(lr, default=float))
    Path("tests/golden/model.json").write_text(json.dumps(gold))
