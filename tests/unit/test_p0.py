import hashlib
import json
import time
from pathlib import Path

from api.core.synth import generate
from api.store.registry import graph


def test_model():
    p = Path("models/cascade-v1/model.json")
    t = time.perf_counter()
    heads = json.loads(p.read_bytes())
    print("load ms", 1000 * (time.perf_counter() - t), p.stat().st_size)
    assert time.perf_counter() - t < 0.1 and p.stat().st_size < 500000

    def walk(tree, x):
        while isinstance(tree, list):
            i, v, lhs, rhs = tree
            tree = lhs if x[i] <= v else rhs
        return tree

    gold = json.loads(Path("tests/golden/model.json").read_text())
    assert len(gold) == 100 and len(heads) == 2
    for x, a, b in gold:
        for head, y in zip(heads, (a, b)):
            assert abs(sum(walk(tree, x) for tree in head["trees"]) - y) < 1e-6
    for h in json.loads(p.with_name("card.json").read_text())["heads"]:
        assert (
            h["auc"] >= 0.8
            and h["ece"] <= 0.03
            and h["brier"] <= 0.16
            and h["coverage"] >= 0.95
        )


def test_reproduce():
    def digest():
        h = hashlib.sha256()
        for r in generate():
            h.update(repr(r).encode())
        return h.hexdigest()

    assert digest() == digest()
    card = json.loads(Path("corpora/w1.card.json").read_text())
    assert (
        hashlib.sha256(Path("corpora/w1.jsonl.zst").read_bytes()).hexdigest()
        == card["sha256"]
    )
    assert graph() == json.loads(Path("architecture.lock.json").read_text())
