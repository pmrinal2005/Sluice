import json
import time

from fastapi import APIRouter, HTTPException, Request

from api.core import redact, rules, vault
from api.routes.policies import packs, tables
from api.store import ledger

router = APIRouter()


def check(p, force=False):
    start = time.perf_counter()
    state = p.get("state", 0) if type(p.get("state", 0)) is int else -1
    to = state
    decision = rules.Verdict()
    block = False
    tools = []
    try:
        args = p.get("args", {})
        args = json.loads(args) if isinstance(args, str) else args
        if not isinstance(args, dict):
            raise ValueError
        ctx = {**p, **args}
        if "tool" in p:
            ctx["tool"] = p["tool"]
        trigger = p.get(
            "trigger", "tool_call" if "tool" in ctx or "sql" in ctx else "request_in"
        )
        if any(k in ctx for k in ("sql", "query", "tool")):
            trigger = "tool_call"
        ctx.setdefault("tool", "sql" if "sql" in ctx else "")
        if state < 0 or state >= 64 or trigger not in rules.triggers:
            raise ValueError
        if p.get("contract_id"):
            table = tables[p["contract_id"]]
            to = table.step(
                state,
                p.get(
                    "event",
                    "tool:" + ctx["tool"] if trigger == "tool_call" else "llm:call",
                ),
            )
            tools = table.tools(to)
            if to < 0:
                raise ValueError
        for pack in packs.values():
            result = rules.evaluate(pack, trigger, ctx)
            if rules.priority.index(result.verdict) > rules.priority.index(
                decision.verdict
            ):
                decision = result
            if (force or pack.mode == "enforce") and result.verdict not in (
                "redact",
                "allow",
            ):
                block = True
    except (TypeError, ValueError, KeyError):
        decision = rules.Verdict("stop", "contract.invalid")
        block = True
    return dict(
        verdict=decision.verdict,
        rule_id=decision.rule_id,
        blocked=block,
        state=state,
        to=to,
        tools=tools,
        us=round((time.perf_counter() - start) * 1e6),
    )


async def audit(p, force=False, dry=False):
    r = check(p, force)
    r["blocked"] &= not dry
    row = await ledger.record(
        state=r["state"],
        to=r["to"],
        us=r["us"],
        rule_id=r["rule_id"],
        verdict=r["verdict"],
        seq=int(p.get("seq", 0)),
    )
    return {**r, "trace_id": row["trace_id"], "seq": row["seq"]}


@router.post("/v1/guard/check")
async def guard(p: dict, request: Request):
    return await audit(
        p, dry=request.headers.get("X-Sluice-Dry-Run", "").lower() == "true"
    )


@router.post("/v1/redact/preview")
async def preview(p: dict):
    v = vault.Vault()
    vault.current.set(v)
    try:
        text, counts = redact.redact(p["text"])
        return dict(text=text, counts=counts)
    except (KeyError, TypeError, ValueError):
        raise HTTPException(422)
    finally:
        v.zeroize()
