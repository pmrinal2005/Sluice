import hashlib
import json
import random
from pathlib import Path

import zstandard as zstd


def generate():
    rng = random.Random(42)
    ids = list(range(78000)) + [
        k + 40 * rng.randrange(1950) for k in range(40) for _ in range(550)
    ]
    rng.shuffle(ids)
    lines = []
    for i, j in enumerate(ids):
        k = j % 40
        task = "classify" if k < 16 else "extract" if k < 30 else "reason"
        lines.append(
            json.dumps(
                {
                    "request_id": i,
                    "skeleton": k,
                    "task": task,
                    "prompt": f"{task} using rubric {k}: batch {j}",
                },
                separators=(",", ":"),
            )
            + "\n"
        )
    buf = zstd.ZstdCompressor(level=9).compress("".join(lines).encode())
    Path("corpora/w1.jsonl.zst").write_bytes(buf)
    card = {
        "name": "W1",
        "seed": 42,
        "requests": len(ids),
        "duplicates": len(ids) - len(set(ids)),
        "skeletons": 40,
        "mix": {
            t: sum(a <= j % 40 < b for j in ids)
            for t, a, b in [
                ("classify", 0, 16),
                ("extract", 16, 30),
                ("reason", 30, 40),
            ]
        },
        "sha256": hashlib.sha256(buf).hexdigest(),
        "bytes": len(buf),
    }
    print(card)
    Path("corpora/w1.card.json").write_text(json.dumps(card, indent=2))


if __name__ == "__main__":
    generate()
