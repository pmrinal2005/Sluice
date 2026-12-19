import hashlib
import json
import re
import uuid
from array import array
from pathlib import Path

from fastapi import APIRouter, HTTPException

from api.core import contracts, redact, rules
from api.store import pg, redis

router = APIRouter()
packs = {}
tables = {}


async def save(spec):
    pack = rules.compile_pack(spec)
    raw = json.dumps(spec)
    if not re.fullmatch("[a-z-]{1,40}", pack.name) or redact.detect(raw):
        raise ValueError
    await pg.query(
        "insert into policy_packs values ('demo',%s,1,%s,%s) on conflict(tenant,name,version) do update set mode=excluded.mode,spec=excluded.spec",
        (pack.name, pack.mode, raw),
    )
    packs[pack.name] = pack
    await redis.put("rulepack:" + pack.name, raw.encode(), 600)


async def init():
    for spec, mode in await pg.query(
        "select spec,mode from policy_packs where tenant='demo'"
    ):
        spec["mode"] = mode
        packs[spec["name"]] = rules.compile_pack(spec)
    for path in sorted(Path("policies").glob("*.json")):
        if path.stem not in packs:
            await save(json.loads(path.read_text()))
    for i, d, a in await pg.query(
        "select id,dfa,alphabet from contracts where tenant='demo'"
    ):
        tables[str(i)] = contracts.Table(array("i", d), a)


@router.get("/v1/policies/packs")
async def listing():
    return [
        dict(name=p.name, mode=p.mode, count=len(p.rules))
        for p in sorted(packs.values(), key=lambda x: x.name)
    ]


@router.post("/v1/policies/packs")
async def add(spec: dict):
    if spec.get("name") in packs:
        raise HTTPException(409)
    try:
        await save(spec)
    except (ValueError, KeyError, TypeError):
        raise HTTPException(422)
    return await listing()


@router.post("/v1/policies/{pack}/mode")
async def change(pack: str, p: dict):
    mode = p.get("mode")
    if pack not in packs or mode not in ("shadow", "enforce"):
        raise HTTPException(422)
    async with pg.pool.connection() as c:
        await c.execute(
            "update policy_packs set mode=%s where name=%s and tenant='demo'",
            (mode, pack),
        )
        await c.execute(
            "insert into system_events(tenant,kind,digest) values('demo','mode',%s)",
            (hashlib.sha256((pack + mode).encode()).digest(),),
        )
    packs[pack].mode = mode
    return await listing()


@router.post("/v1/contracts")
async def learn(p: dict):
    try:
        if redact.detect(json.dumps(p)):
            raise ValueError
        table = contracts.learn(p["traces"], p.get("negatives", []))
    except (ValueError, KeyError, TypeError, TimeoutError):
        raise HTTPException(422)
    i = str(uuid.uuid4())
    tables[i] = table
    raw = table.data.tobytes()
    await pg.query(
        "insert into contracts values(%s,'demo',%s,%s)",
        (i, raw, json.dumps(table.alphabet)),
    )
    await redis.put("ctr:" + i, raw, 600)
    return await contract(i)


@router.get("/v1/contracts/{id}")
async def contract(id: str):
    if id not in tables:
        raise HTTPException(404)
    return {"id": id, "transitions": tables[id].transitions()}
