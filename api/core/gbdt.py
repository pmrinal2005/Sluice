import bisect
import json
import math
from array import array
from pathlib import Path
from typing import Any

Head = tuple[array[float], list[int], list[float], list[float]]


def load(path: str) -> list[Head]:
    p = Path(path)
    out = []
    if not p.exists():
        return [
            (array("f", w), [], [], [])
            for w in json.loads(p.with_name("lr_fallback.json").read_bytes())
        ]
    for head in json.loads(p.read_bytes()):
        buf = array("f")

        def add(t: Any, buf: array[float] = buf) -> int:
            if isinstance(t, list):
                i, v, left, r = t
                buf.extend([i, v, add(left), add(r)])
            else:
                buf.extend([-1, t, 0, 0])
            return len(buf) - 4

        out.append((buf, [add(t) for t in head["trees"]], head["x"], head["y"]))
    return out


def predict(model: Head, x: array[float]) -> float:
    b, roots, xs, ys = model
    score = 0.0
    if not roots:
        score = b[0] + sum(a * c for a, c in zip(b[1:], x))
    for i in roots:
        while b[i] >= 0:
            i = int(b[i + 2 + (x[int(b[i])] > b[i + 1])])
        score += b[i + 1]
    p = 1 / (1 + math.exp(-max(-100, score)))
    if not xs:
        return p
    j = bisect.bisect_right(xs, p)
    if not j or j == len(xs):
        return ys[0 if not j else -1]
    return ys[j - 1] + (ys[j] - ys[j - 1]) * (p - xs[j - 1]) / (xs[j] - xs[j - 1])
