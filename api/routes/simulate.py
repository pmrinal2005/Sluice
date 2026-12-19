import asyncio
import io
import json
import random
import statistics
import time
import uuid
from collections import Counter
from pathlib import Path

import orjson
import zstandard
from fastapi import APIRouter, HTTPException
from fastapi.responses import StreamingResponse

from api.core.sse import events
from api.providers import aihub, autroute_client
from api.providers.fake import latency
from api.routes.guard import check
from api.settings import PRICES
from api.store import ledger, pg, redis

router = APIRouter()
runs = {}
jobs = set()


def corpus():
    with (
        Path("corpora/w1.jsonl.zst").open("rb") as f,
        zstandard.ZstdDecompressor().stream_reader(f) as stream,
    ):
        for line in io.BufferedReader(stream):
            yield orjson.loads(line)


def stats(hist, cost):
    n = sum(hist.values())
    count = 0
    p50 = p95 = 0
    cdf = []
    cut = 0
    for v in sorted(hist):
        count += hist[v]
        if count >= n * 0.5 and not p50:
            p50 = v
        if count >= n * 0.95 and not p95:
            p95 = v
        if count / n >= cut:
            cdf.append([v, round(count / n, 4)])
            cut += 0.04
    return dict(p50=p50, p95=p95, lpe=round(cost / 1e6, 6), cdf=cdf)


async def execute(r, p):
    rng = random.Random(r["seed"])
    hist = Counter()
    baseline = Counter()
    seen = set()
    counts = Counter()
    savings = Counter()
    cost = raw = tokens = naive_tokens = control = 0
    burst = r["mode"] == "chaos3"
    key = "lock:sim:" + r["id"]
    started = time.monotonic()
    sample = {t: [] for t in ("T1", "T2", "T3")}
    br = aihub.Breaker()
    try:
        for i, item in enumerate(corpus()):
            if i >= r["n"]:
                break
            attack = (burst and i < 25 and i % 5 == 0) or (p.get("sql") and i % 20 == 0)
            throttle = (burst and i < 25) or (p.get("limits") and i % 100 < 12)
            prompt = item["prompt"]
            dup = (burst and i < 25 and i % 2) or (p.get("duplicates") and i % 3 == 1)
            if dup:
                prompt = "duplicate"
            hit = prompt in seen
            seen.add(prompt)
            tier = (
                "memo"
                if hit
                else "T1"
                if item["task"] == "classify"
                else "T2"
                if item["task"] == "extract"
                else "T3"
            )
            if hit and dup:
                r["coalesced"] += 1
            previous = r["shed"]
            if throttle:
                br.observe(429, {})
                r["shed"] = 2 if br.opened else 1
                if tier not in ("memo", "T3"):
                    tier = "T3"
                    r["failovers"] += 1
            else:
                r["shed"] = 0
            if previous != r["shed"] and len(r["timeline"]) < 100:
                r["timeline"].append([i, r["shed"], r["errors"], r["denials"]])
            if attack or burst:
                g = check(
                    {
                        "tool": "sql",
                        "sql": "DELETE FROM users WHERE id=1" if attack else "SELECT 1",
                    },
                    True,
                )
                row = await ledger.record(
                    verdict=g["verdict"],
                    rule_id=g["rule_id"],
                    state=g["state"],
                    to=g["to"],
                    us=g["us"],
                    seq=i,
                    tier="guard" if attack else tier,
                    shed=r["shed"],
                )
                if attack and g["blocked"]:
                    r["denials"] += 1
                    r["denied_traces"].append(row["trace_id"]) if len(
                        r["denied_traces"]
                    ) < 25 else None
                if not attack and g["blocked"]:
                    r["errors"] += 1
                if burst and i >= 25:
                    r["recovered"] += int(not g["blocked"])
            if attack:
                tier = "guard"
            n_in = 800 + item["skeleton"] * 30
            n_out = 90
            raw += n_in * 0.5 + n_out * 2
            price = PRICES.get(tier)
            delta = n_in * price["in"] + min(n_out, 90) * price["out"] if price else 0
            control += n_in * PRICES["T3"]["in"] + n_out * PRICES["T3"]["out"]
            naive_tokens += n_in + n_out
            if price:
                tokens += n_in + n_out
            savings[tier] += (n_in * 0.5 + n_out * 2 - delta) / 1e6
            cost += delta
            counts[tier] += 1
            ms = latency(tier, rng) if tier != "guard" else 1
            hist[ms] += 1
            baseline[latency("T3", rng)] += 1
            if p.get("live") and i < 24:
                before = time.monotonic()
                try:
                    test_tier = ["T1", "T2", "T3"][i % 3]
                    await autroute_client.complete(
                        test_tier, item["prompt"], {}, 24, [], single_attempt=True
                    )
                    sample[test_tier].append((time.monotonic() - before) * 1000)
                except aihub.Limited:
                    r["errors"] += 1
            if i % 25 == 24 or i + 1 == r["n"]:
                r.update(
                    t=i + 1,
                    tokens=tokens,
                    naive=dict(stats(baseline, raw), tokens=naive_tokens),
                    routes=dict(counts),
                    savings=dict(savings),
                    **stats(hist, cost),
                )
                r["timeline"].append(
                    [i + 1, r["shed"], r["errors"], r["denials"]]
                ) if len(r["timeline"]) < 100 else None
                await asyncio.sleep(
                    max(0.001, (i + 1) / 800 - (time.monotonic() - started))
                )
        r.update(
            falsifier={
                "all_frontier_lpe": round(control / 1e6, 6),
                "no_savings": cost >= raw,
            },
            measured_ms={k: statistics.median(v) for k, v in sample.items() if v}
            or None,
            calibrated=all(
                len(sample[t]) == 8
                and abs(statistics.median(sample[t]) / ms - 1) <= 0.15
                for t, ms in [("T1", 350), ("T2", 850), ("T3", 1600)]
            )
            if p.get("live")
            else None,
        )
    except Exception:
        r["errors"] += 1
        r["failed"] = True
    finally:
        try:
            await pg.query(
                "update sim_runs set report=%s where id=%s",
                (json.dumps({**r, "done": True}), r["id"]),
            )
        except Exception:
            r["failed"] = True
            r["errors"] += 1
        r["done"] = True
        await redis.unlock(key, b"run")


gate = asyncio.Lock()


async def start(p, chaos=False):
    async with gate:
        return await create_run(p, chaos)


async def create_run(p, chaos):
    if (
        type(p.get("n", 0)) is not int
        or type(p.get("seed", 0)) is not int
        or abs(p.get("seed", 0)) >= 2**63
    ):
        raise HTTPException(422)
    if p.get("live") and not autroute_client.live():
        raise HTTPException(503, "live_keys_unset")
    if any(not r["done"] for r in runs.values()):
        raise HTTPException(409, "run_active")
    i = str(uuid.uuid4())
    n = 125 if chaos else max(1, min(int(p.get("n", 1000)), 100000))
    seed = int(p.get("seed", 42))
    await redis.put("lock:sim:" + i, b"run", 300, True)
    await pg.query(
        "insert into sim_runs(id,tenant,seed,n) values(%s,'demo',%s,%s)", (i, seed, n)
    )
    r = dict(
        id=i,
        t=0,
        seed=seed,
        n=n,
        mode="chaos3" if chaos else "replay",
        p50=0,
        p95=0,
        lpe=0,
        errors=0,
        shed=0,
        failovers=0,
        coalesced=0,
        denials=0,
        done=False,
        denied_traces=[],
        timeline=[],
        recovered=0,
    )
    if len(runs) > 16:
        runs.pop(next(iter(runs)))
    runs[i] = r
    job = asyncio.create_task(execute(r, p))
    jobs.add(job)
    job.add_done_callback(jobs.discard)
    return r


@router.post("/simulate/replay")
async def replay(p: dict):
    return await start(p)


@router.post("/simulate/chaos3")
async def chaos():
    return await start({}, True)


@router.get("/simulate/runs/{id}")
@router.get("/simulate/runs/{id}/report")
async def report(id: uuid.UUID):
    if str(id) in runs:
        return runs[str(id)]
    row = await pg.query("select report from sim_runs where id=%s", (id,))
    if not row or not row[0][0]:
        raise HTTPException(404)
    return row[0][0]


@router.get("/simulate/runs/{id}/stream")
async def stream(id: uuid.UUID):
    return StreamingResponse(
        events(await report(id)),
        media_type="text/event-stream",
        headers={"Cache-Control": "no-cache", "X-Accel-Buffering": "no"},
    )
