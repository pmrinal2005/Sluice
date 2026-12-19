import asyncio
import json
import time
from pathlib import Path

from api.core import contracts, rules, shed
from api.providers.aihub import Breaker
from api.routes import complete, guard, policies
from api.store import pg, registry


def test_gold(client):
    assert len(rules.registry) == 30
    for name, t, ctx, v in [
        ("readonly-sql", "tool_call", {"sql": "DELETE FROM users"}, "stop"),
        (
            "tool-scope",
            "tool_call",
            {"tool": "transfer", "amount": 20000},
            "require_approval",
        ),
        ("dpdp-pii-shield", "request_in", {"pii": 1}, "redact"),
        (
            "strict-json",
            "llm_output",
            {"schema": {"type": "string"}, "output": 4},
            "redact",
        ),
        ("loop-breaker", "state_change", {"steps": 25}, "stop"),
        ("spend-cap", "request_in", {"tokens": 8000}, "stop"),
    ]:
        assert rules.evaluate(policies.packs[name], t, ctx).verdict == v
    assert registry.graph() == client.get("/.well-known/architecture.json").json()
    paths = client.get("/openapi.json").json()["paths"]
    assert all(r.split()[0].lower() in paths[r.split()[1]] for r in registry.BINDINGS)


def test_holdout(client):
    d = contracts.learn(
        [
            ["llm:call", "guard:verdict", "agent:finish"],
            ["llm:call", "tool:lookup", "ret:ok"],
            ["llm:call", "tool:lookup", "ret:error"],
        ],
        [
            ["ret:ok"],
            ["ret:error"],
            ["llm:call", "ret:ok"],
            ["llm:call", "ret:error"],
            ["guard:verdict"],
            ["llm:call", "agent:finish"],
            ["agent:finish"],
        ],
    )
    fp = pos = 0
    for line in Path("corpora/eval/dfa-holdout.jsonl").read_text().splitlines():
        c = json.loads(line)
        s = 0
        for a in c["events"]:
            s = d.step(s, a)
        if c["allow"]:
            pos += 1
            fp += s < 0
        else:
            assert s < 0
    assert fp / pos < 0.02
    print("DFA FPR", fp / pos)
    tp = denied = actual = 0
    for line in Path("corpora/eval/rule-adversarial.jsonl").read_text().splitlines():
        c = json.loads(line)
        v = guard.check(c, True)["blocked"]
        denied += v
        actual += c["deny"]
        tp += v and c["deny"]
    assert tp / denied >= 0.95 and tp / actual >= 0.9
    print("precision, recall", tp / denied, tp / actual)


def test_bypass(client):
    path = "/v1/policies/readonly-sql/mode"
    old = policies.packs["readonly-sql"].mode
    try:
        assert client.post(path, json={"mode": "enforce"}).is_success
        for bypass in ("true", "false"):
            r = client.post(
                "/v1/complete",
                json={"tool": "sql", "args": {"sql": "DELETE FROM users WHERE id=1"}},
                headers={"X-Sluice-Bypass-Cache": bypass},
            )
            assert r.status_code == 403 and r.json()["guard"]["rule_id"].startswith(
                "readonly-sql"
            )
    finally:
        client.post(path, json={"mode": old})


def test_chaos(client):
    r = client.post("/simulate/chaos3").json()
    url = "/simulate/runs/" + r["id"]
    s = client.get(url + "/stream")
    assert "data: " in s.text
    report = client.get(url + "/report").json()
    assert (
        report["errors"] == 0
        and report["recovered"] >= 99
        and report["denials"] == 5
        and report["failovers"] > 0
        and report["coalesced"] > 0
    )
    rows = client.portal.call(
        pg.query,
        "select trace_id from request_ledger where verdict='stop' and rule_id like 'readonly-sql.%%' and trace_id::text=any(%s)",
        (report["denied_traces"],),
    )
    assert len(rows) == 5
    print("recovery", report["recovered"], "SQL denials linked", len(rows))
    i = client.post("/api/ops/evidence", json={"id": r["id"]}).json()["id"]
    assert client.get(f"/api/ops/evidence/{i}/verify").json()["verified"]
    assert client.get("/api/ops/summary").json()["chain"]["verified"]


def test_breaker():
    b = Breaker()
    for i in range(10):
        b.observe(429 if i < 3 else 200, {})
    assert not b.admit(1)
    b.opened = time.monotonic() - 16
    for _ in range(2):
        assert b.admit(1)
        b.observe(200, {})
    assert not b.opened
    b.observe(
        200, {"x-ratelimit-remaining-tokens": "3", "x-ratelimit-reset-tokens": "2m5s"}
    )
    assert not b.admit(4)
    assert [
        shed.level({"now": i * 31, "rss": 241 if i <= 4 else 0}) for i in range(1, 9)
    ] == [1, 2, 3, 4, 3, 2, 1, 0]


def test_single(client, monkeypatch):
    calls = []

    async def echo(*args):
        calls.append(1)
        await asyncio.sleep(0.08)
        return '"ok"'

    monkeypatch.setattr(complete, "provider", echo)
    from concurrent.futures import ThreadPoolExecutor

    with ThreadPoolExecutor(24) as t:
        results = list(
            t.map(
                lambda _: client.post(
                    "/v1/complete",
                    json={
                        "prompt": "single",
                        "temperature": 0,
                        "schema": {"type": "string"},
                        "model_snapshot_id": "fake-v1",
                    },
                ),
                range(50),
            )
        )
    assert len(calls) == 1 and all(r.is_success for r in results)


def test_spool(client):
    from api.store import blob, ledger

    async def spool():
        return await ledger.record(shed=4, verdict="stop", rule_id="test.shed")

    row = client.portal.call(spool)
    assert row["row_hash"].encode() in client.portal.call(blob.object_io, ledger.spool)
    for _ in range(35):
        time.sleep(0.05)
        if not client.portal.call(blob.object_io, ledger.spool):
            break
    assert client.portal.call(ledger.recent, 1)[0]["row_hash"] == row["row_hash"]


def test_scope(client):
    path = "/v1/policies/tool-scope/mode"
    try:
        client.post(path, json={"mode": "enforce"})
        for args in ["{", "{}"]:
            r = client.post(
                "/v1/guard/check",
                json={"tool": "unlisted", "args": args, "trigger": "request_in"},
                headers={"X-Sluice-Bypass-Cache": "true"},
            )
            assert r.json()["blocked"]
            assert not client.post(
                "/v1/guard/check",
                json={"tool": "unlisted", "args": args},
                headers={"X-Sluice-Dry-Run": "true"},
            ).json()["blocked"]
    finally:
        client.post(path, json={"mode": "shadow"})


def test_hub_mock(client, monkeypatch):
    import httpx

    from api.providers import aihub

    captured = []

    async def post(url, **kw):
        captured.append(kw["json"])
        text = kw["json"]["messages"][0]["content"]
        return httpx.Response(
            200,
            headers={
                "x-ratelimit-remaining-tokens": "12000",
                "x-ratelimit-reset-tokens": "1m",
            },
            json={"choices": [{"message": {"content": text}}]},
        )

    monkeypatch.setenv("GROQ_API_KEY", "sandbox-test")
    monkeypatch.setattr(aihub.http, "post", post)
    payload = {"prompt": "Contact test@example.org"}
    r = client.post("/v1/complete", json=payload)
    assert (
        r.status_code == 200
        and r.json()["output"] == payload["prompt"]
        and "test@example.org" not in str(captured)
        and "⟦PII:EMAIL:1⟧" in str(captured)
    )
    assert client.post("/v1/complete", json={"prompt": "x" * 262144}).status_code == 413


def test_contract_api(client):
    body = {
        "traces": [["llm:call", "tool:search", "ret:ok"]],
        "negatives": [["tool:search"], ["ret:ok"], ["llm:call", "ret:ok"]],
    }
    r = client.post("/v1/contracts", json=body)
    assert r.status_code == 200
    contract_id = r.json()["id"]
    assert client.get("/v1/contracts/" + contract_id).json()["transitions"]
    g = client.post(
        "/v1/guard/check", json={"event": "llm:call", "contract_id": contract_id}
    ).json()
    assert g["tools"] == ["search"]
    assert client.post(
        "/v1/guard/check",
        json={"tool": "transfer", "contract_id": contract_id, "state": g["to"]},
    ).json()["blocked"]


def test_slice_attempt_limit(client, monkeypatch):
    from api.providers import aihub

    calls = []

    async def fail(name, *a):
        calls.append(name)
        raise aihub.Limited

    for name in ["GROQ", "GEMINI", "OPENROUTER"]:
        monkeypatch.setenv(name + "_API_KEY", "mock")
    monkeypatch.setattr(aihub, "call", fail)
    i = client.post("/simulate/replay", json={"n": 50, "live": True}).json()["id"]
    url = "/simulate/runs/" + i
    client.get(url + "/stream")
    r = client.get(url + "/report").json()
    assert len(calls) == 24 and r["errors"] == 24 and r["calibrated"] is False
