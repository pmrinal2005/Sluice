import asyncio
import hashlib
import hmac
import json
import random
import secrets
import time
from pathlib import Path

import msgpack
import orjson
from fastapi import APIRouter, HTTPException, Request
from fastapi.responses import JSONResponse

from api import settings
from api.core import (
    accept,
    budget,
    features,
    gbdt,
    merkle,
    policy,
    prompt_ir,
    redact,
    repair,
    rescue,
    shed,
    vault,
)
from api.observability.logs import event
from api.observability.metrics import stats
from api.observability.spans import tracer
from api.providers import aihub, autroute_client
from api.routes.guard import check
from api.store import ledger, pg, redis, telemetry

router = APIRouter()
heads = []
provider = autroute_client.complete
rechecks = set()


async def recheck(bucket, prompt, schema, tier, limit, expected):
    # Only placeholder text is retained. Never pass the caller vault to this task.
    try:
        text = await provider(tier, prompt, schema, limit, [])
        value, _, valid = repair.repair(text, schema)
        different = int(not valid or value != expected)
        score = float(await redis.get("csum:score:" + bucket) or b"0")
        score = max(0, score + different - 0.05)
        await redis.put("csum:score:" + bucket, str(score).encode(), 86400)
        if score > 5:
            await redis.put("csum:disabled:" + bucket, b"1", 86400)
            await pg.query(
                "insert into outbox_jobs(tenant,key_digest,status,attempts) values('demo',%s,'recalibrate',0)",
                (bytes.fromhex(bucket),),
            )
        await ledger.record(
            k=bucket, tier=tier, verdict="disagree" if different else "match"
        )
    except aihub.Limited:
        stats["recheck_limited"] += 1


mu = 1
pg_down = False
cost_ewma = 0.0
slow_since = 0.0


def streaming_digest(data):
    mac = hmac.new(settings.SECRET, digestmod=hashlib.sha256)
    for i in range(0, len(data), 65536):
        mac.update(memoryview(data)[i : i + 65536])
    return mac.digest()


def rss():
    try:
        return int(Path("/proc/self/statm").read_text().split()[1]) / 256
    except OSError:
        return 0


def decision(p, v):
    prompt = "\n".join(
        m["content"] for m in p.get("messages", [{"content": p.get("prompt", "")}])
    )
    clean, counts = redact.redact(prompt)
    q = {"prompt": clean, "schema": p.get("schema", {}), "tools": p.get("tools", [])}
    segs = prompt_ir.parse_segments(q)
    root = merkle.merkle_root(
        [
            merkle.h(b"\1" + k.encode() + prompt_ir.canonicalize((k, s)).encode())
            for k, s in segs
        ]
    )
    salt = settings.SECRET
    key = merkle.request_key(
        root,
        prompt_ir.slots_hash(segs),
        hmac.digest(salt, orjson.dumps(v.values), "sha256"),
        p.get("model_snapshot_id", "").encode(),
        streaming_digest(orjson.dumps(p, option=orjson.OPT_SORT_KEYS)),
        b"",
        salt,
    ).hex()
    x = features.extract(q)
    scores = [
        (100 * gbdt.predict(m, x) + 50 * prior) / 150
        for m, prior in zip(heads, [0.5, 0.8])
    ]
    tiers = policy.plan([1, 4, 30], scores, [0.1, 0.05], mu, ["T1", "T2", "T3"])
    a, b = rescue.rescue_harm(x)
    if a <= b:
        tiers = tiers[:1]
    return clean, counts, key, tiers


@router.post("/v1/complete")
async def complete(p: dict, request: Request):
    global slow_since
    if (
        not isinstance(p.get("schema", {}), dict)
        or not isinstance(p.get("tools", []), list)
        or any(
            not isinstance(p.get(k, 1), (float, int)) or not 0 <= p.get(k, 1) <= 1e12
            for k in ("budget_cap_lpe", "deadline_ms", "max_tokens")
        )
    ):
        raise HTTPException(422, "invalid_input")
    v = vault.Vault()
    vault.current.set(v)
    start = time.monotonic()
    dry = request.headers.get("X-Sluice-Dry-Run", "").lower() == "true"
    bypass = request.headers.get("X-Sluice-Bypass-Cache", "").lower() == "true"
    owner = None
    flight = ""
    outgoing = 0
    stage = shed.level(
        {
            "rss": rss(),
            "pg_down": pg_down,
            "slow_seconds": time.monotonic() - slow_since if slow_since else 0,
            "limited": sum(bool(b.opened) for b in aihub.breakers.values()) >= 2,
            "breaker_seconds": max(
                [
                    time.monotonic() - b.opened
                    for b in aihub.breakers.values()
                    if b.opened
                ]
                or [0]
            ),
        }
    )
    try:
        try:
            prompt, counts, key, tiers = decision(p, v)
        except (KeyError, ValueError, TypeError, AttributeError):
            raise HTTPException(422, "invalid_input")
        guard = check({**p, "pii": counts})
        duration = time.monotonic() - start
        slow_since = (slow_since or start) if duration > 0.012 else 0.0
        stats["decision_compute_us"] = round(duration * 1e6)
        verdict, rule = guard["verdict"], guard["rule_id"]
        if "APPROVAL" in counts:
            verdict, rule = "require_approval", "entropy"
        tools = [
            t
            for t in p.get("tools", [])
            if isinstance(t, dict)
            and t.get("function", {}).get("name") in guard["tools"]
            and not check(
                {"trigger": "tool_call", "tool": t["function"]["name"]}, True
            )["blocked"]
        ]
        if tools:
            tools = await aihub.triage(tools)
        if stage == 2:
            tiers = tiers[:1]
        safe = (
            prompt_ir.memo_safe(p)
            and not bypass
            and not dry
            and not p.get("contract_id")
        )
        if autroute_client.live():
            safe = (
                safe
                and p.get("model_snapshot_id") == settings.MODELS[tiers[0]]["model"]
                and not p.get("tenant_state")
            )
        bucket = merkle.h(
            prompt_ir.canonicalize(("INSTRUCTION", prompt)).encode()
        ).hex()
        if safe and await redis.get("csum:disabled:" + bucket):
            safe = False
        cache = "memo:v1:" + key
        schema = p.get("schema", {})
        used = cost = 0
        tier = "guard"
        kind = None

        async def finish(status, output=None, **extra):
            global cost_ewma
            cost_ewma = 0.95 * cost_ewma + 0.05 * cost
            row = await ledger.record(
                state=guard["state"],
                to=guard["to"],
                us=guard["us"],
                k=key,
                verdict=verdict,
                rule_id=rule,
                pii=counts,
                tier=tier,
                tokens_in=used - outgoing,
                shed=stage,
                tokens_out=outgoing,
                lpe_micros=round(cost),
                latency_ms=int((time.monotonic() - start) * 1000),
                repair=kind,
            )
            await telemetry.note(row)
            event("completion", status=status, pii_count=sum(counts.values()))
            stats["requests_total"] += 1
            return JSONResponse(
                dict(
                    output=output,
                    route=tier,
                    guard={"verdict": verdict, "rule_id": rule},
                    cache=tier == "memo",
                    usage=dict(tokens=used, lpe_micros=cost),
                    evidence={"trace_id": row["trace_id"], "hash": row["row_hash"]},
                    **extra,
                ),
                status,
            )

        if (guard["blocked"] or "APPROVAL" in counts) and not dry:
            return await finish(403)
        hit = await redis.get(cache) if safe else None
        if not hit and stage >= 3:
            if stage == 3:
                await pg.query(
                    "insert into outbox_jobs(tenant,key_digest,status,attempts) values('demo',%s,'queued',0)",
                    (bytes.fromhex(key),),
                )
            response = await finish(202 if stage == 3 else 503)
            response.headers["Retry-After"] = "30"
            return response
        if not hit and safe:
            flight = "sf:" + key
            token = secrets.token_bytes(16)
            while not await redis.put(flight, token, 8, True):
                await asyncio.sleep(0.01 + random.random() * 0.004)
                hit = await redis.get(cache)
                if hit:
                    stats["coalesced_total"] += 1
                    break
                if time.monotonic() - start > 8:
                    return await finish(504)
            if not hit:
                owner = token
                hit = await redis.get(cache)
        if not hit and not stage and time.monotonic() - start < 0.025:
            await telemetry.nominate(prompt, tiers[0])
        limited = False
        missing = 0
        cap = float(p.get("budget_cap_lpe", 1e8))
        deadline = min(12000, int(p.get("deadline_ms", 12000)))
        for tier in (["memo"] if hit else []) + tiers:
            if tier == "memo":
                text = msgpack.unpackb(hit)
            else:
                price = settings.PRICES[tier]
                tin = max(1, len(prompt.encode()) // 4)
                remain = deadline - int((time.monotonic() - start) * 1000)
                limit = budget.plan_budget(
                    tier,
                    remain,
                    cap - cost - tin * price["in"],
                    min(
                        settings.MODELS[tier]["max_tokens"],
                        int(p.get("max_tokens", 220)),
                    ),
                )
                if not limit:
                    break
                with tracer.start_as_current_span("gen_ai.chat") as span:
                    span.set_attribute(
                        "gen_ai.request.model", settings.MODELS[tier]["model"]
                    )
                    try:
                        text = await asyncio.wait_for(
                            provider(tier, prompt, schema, limit, tools), remain / 1000
                        )
                    except aihub.Limited:
                        limited = True
                        continue
                    except TimeoutError:
                        return await finish(504, error="deadline")
                out = max(1, len(text) // 4)
                used += tin + out
                outgoing += out
                cost += tin * price["in"] + out * price["out"]
            post = check(
                {
                    "trigger": "llm_output",
                    "tokens": used,
                    "lpe": cost,
                    "pii": redact.detect(text),
                }
            )
            if post["blocked"] and not dry:
                verdict, rule = post["verdict"], post["rule_id"]
                return await finish(403)
            if schema:
                value, kind, ok = repair.repair(text, schema)
                if not ok or not accept.verify(value, schema, p):
                    continue
                text = json.dumps(value, ensure_ascii=False)
            if (
                tier == "memo"
                and stage == 0
                and autroute_client.live()
                and secrets.randbelow(100) == 0
                and len(rechecks) < 2
            ):
                from contextvars import Context

                task = asyncio.create_task(
                    recheck(
                        bucket,
                        prompt,
                        schema,
                        tiers[0],
                        min(
                            settings.MODELS[tiers[0]]["max_tokens"],
                            int(p.get("max_tokens", 220)),
                        ),
                        value,
                    ),
                    context=Context(),
                )
                rechecks.add(task)
                task.add_done_callback(rechecks.discard)
            restored, missing = v.rehydrate(text)
            if missing:
                if tier != "memo" and tier != tiers[0]:
                    break
                continue
            if safe and tier == tiers[0] and not redact.detect(text):
                await redis.put(cache, msgpack.packb(text), 86400)
            return await finish(200, json.loads(restored) if schema else restored)
        if limited and not missing:
            return await finish(503, error="unavailable")
        return (
            await finish(409, error="rehydration_conflict", unresolved=missing)
            if missing
            else await finish(422, error="budget_or_schema")
        )
    finally:
        v.zeroize()
        if owner:
            await redis.unlock(flight, owner)
