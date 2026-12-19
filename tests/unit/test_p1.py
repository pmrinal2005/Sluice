import resource
import time

import pytest

from api.core import (
    conformal,
    cusum,
    dual,
    features,
    lsh,
    policy,
    prompt_ir,
    redact,
    repair,
    sketches,
    vault,
)
from api.routes import complete
from api.store import ledger, redis


@pytest.mark.parametrize(
    "kind,sample",
    list(
        zip(
            "EMAIL PHONE_IN PAN_IND AADHAAR IFSC UPI_VPA CARD IPV4 DOB API_KEY APPROVAL".split(),
            [
                "demo@example.org",
                "+91 9876543210",
                "ABCDE1234F",
                "2345 6789 0124",
                "HDFC0001234",
                "user@upi",
                "4111111111111111",
                "127.0.0.1",
                "12/12/1990",
                "sk-test987654321ABC",
                "ABCDEFGHJKLMN123456789xyz",
            ],
        )
    ),
)
def test_classes(kind, sample):
    vault.current.set(vault.Vault())
    out, counts = redact.redact(sample)
    assert counts == {kind: 1}
    assert sample not in out
    assert vault.current.get().rehydrate(out) == (sample, 0)


def test_cache(client, monkeypatch):
    async def echo(t, p, *a):
        return '"' + p + '"'

    monkeypatch.setattr(complete, "provider", echo)
    p = {
        "prompt": "a@example.org",
        "temperature": 0,
        "model_snapshot_id": "fake-v1",
        "schema": {"type": "string"},
    }
    for name, hit in [("a", False), ("a", True), ("b", False)]:
        p["prompt"] = name + "@example.org"
        r = client.post("/v1/complete", json=p).json()
        assert r["output"] == p["prompt"] and r["cache"] == hit
    assert "@example.org" not in str(redis.mem)
    assert all(
        not prompt_ir.memo_safe({**p, k: v})
        for k, v in [
            ("temperature", 1),
            ("tools", [1]),
            ("schema", {}),
            ("volatile", True),
            ("tenant_state", 1),
        ]
    )

    async def lost(*a):
        return '"lost"'

    monkeypatch.setattr(complete, "provider", lost)
    assert (
        client.post(
            "/v1/complete", json=p, headers={"X-Sluice-Bypass-Cache": "true"}
        ).status_code
        == 409
    )
    rows = client.portal.call(ledger.recent, 4)
    assert len(rows) == 4 and all(ledger.digest(r) == r["row_hash"] for r in rows)


def test_vectors(client):
    times = []
    for i in range(5000):
        v = vault.Vault()
        vault.current.set(v)
        start = time.perf_counter()
        complete.decision(
            {
                "prompt": f"Classify ticket {i}: user@example.org",
                "schema": {"type": "string"},
            },
            v,
        )
        v.zeroize()
        times.append((time.perf_counter() - start) * 1000)
    rss = resource.getrusage(resource.RUSAGE_SELF).ru_maxrss / 1024
    print("RSS MiB", rss, "decision p99 ms", sorted(times)[4949])
    assert rss < 250 and sorted(times)[4949] < 8


def test_core():
    assert (
        len(features.extract({"prompt": "hello"})) == 24
        and len(lsh.bands(lsh.minhash(["hi"]))) == 16
    )
    assert repair.repair('{X:"5",}', {"properties": {"x": {"type": "integer"}}})[0] == {
        "x": 5
    }
    assert policy.plan([1, 4], [0.25], [0], 0, ["a", "b"]) == ["b"]
    assert dual.update_mu(2, 10, 0, 0.1) == 3
    assert conformal.calibrated([0.8] * 20, [1] * 20, 0.05) == -0.8
    assert cusum.alarm(cusum.update({}, 10, 1, 5))
    bf = sketches.Bloom()
    assert not bf.add(b"a") and bf.add(b"a")
    sketches.HyperLogLog().add(b"a")
    assert sketches.TopK().add(b"a") == 1
