import asyncio
import hashlib
import json
import os
import time
import uuid
from collections.abc import Callable
from typing import Any

from api.core.trajectory import node_hash

from .blob import object_io
from .pg import pool, query

Row = dict[str, Any]
spool = os.getenv("SLUICE_ENV", "dev") + "/demo/spool.ndjson"
queue: asyncio.Queue[tuple[Row, asyncio.Future[Row]]] = asyncio.Queue(800)
fields = [
    "trace_id",
    "seq",
    "k",
    "tier",
    "tokens_in",
    "tokens_out",
    "lpe_micros",
    "latency_ms",
    "verdict",
    "rule_id",
    "ts",
]


def digest(r: Row) -> str:
    return hashlib.blake2b(
        bytes.fromhex(r["prev_hash"])
        + json.dumps([r[f] for f in fields], separators=(",", ":")).encode()
    ).hexdigest()


async def record(**kw: Any) -> Row:
    r: Row = dict(
        trace_id=str(uuid.uuid4()),
        seq=0,
        k="",
        tier="guard",
        tokens_in=0,
        tokens_out=0,
        lpe_micros=0,
        latency_ms=0,
        verdict="allow",
        rule_id="",
    )
    r.update(kw)
    fut: asyncio.Future[Row] = asyncio.get_running_loop().create_future()
    await queue.put((r, fut))
    return await asyncio.shield(fut)


select = """select trace_id::text,seq,encode(k,'hex'),tier,tokens_in,tokens_out,lpe_micros,latency_ms,verdict,rule_id,(extract(epoch from ts)*1000)::bigint,encode(prev_hash,'hex'),encode(row_hash,'hex') from request_ledger where tenant='demo' order by ts desc,seq desc"""


async def recent(n: int) -> list[Row]:
    return [
        dict(zip(fields + ["prev_hash", "row_hash"], row))
        for row in await query(select + " limit %s", (n,))
    ]


async def commit(rows: list[Row]) -> None:
    async with pool.connection() as c:
        async with c.cursor() as cur:
            await cur.executemany(
                "insert into request_ledger values(to_timestamp(%(ts)s/1000.0),'demo',%(trace_id)s,%(seq)s,decode(%(k)s,'hex'),%(tier)s,%(tokens_in)s,%(tokens_out)s,%(lpe_micros)s,%(latency_ms)s,%(verdict)s,%(rule_id)s,decode(%(prev_hash)s,'hex'),decode(%(row_hash)s,'hex')) on conflict do nothing",
                rows,
                returning=False,
            )
            for r in rows:
                if "us" in r:
                    await cur.execute(
                        "insert into contract_events(tenant,trace_id,seq,state_from,state_to,elapsed_us) values('demo',%s,%s,%s,%s,%s)",
                        (r["trace_id"], r["seq"], r["state"], r["to"], r["us"]),
                    )
                if r.get("rule_id"):
                    await cur.execute(
                        "insert into rule_firings(tenant,trace_id,seq,rule_id,verdict) values('demo',%s,%s,%s,%s)",
                        (r["trace_id"], r["seq"], r["rule_id"], r["verdict"]),
                    )
                for cls, count in r.get("pii", {}).items():
                    await cur.execute(
                        "insert into pii_events(tenant,trace_id,class,count) values('demo',%s,%s,%s)",
                        (r["trace_id"], cls, count),
                    )
                if r.get("repair"):
                    await cur.execute(
                        "insert into repair_events(tenant,trace_id,kind,passes) values('demo',%s,%s,1)",
                        (r["trace_id"], r["repair"]),
                    )
                a = bytes.fromhex(r["k"])
                b = bytes.fromhex(r["row_hash"])
                parent = bytes.fromhex(r["prev_hash"])
                await cur.execute(
                    "insert into trajectories values(%s,'demo',%s,%s,%s,%s,%s) on conflict do nothing",
                    (
                        node_hash(parent, r["seq"], r["verdict"], a, b),
                        parent,
                        r["seq"],
                        r["verdict"],
                        a,
                        b,
                    ),
                )


async def writer(ready: Callable[[], None]) -> None:
    # The manifest is constant size. Each NDJSON segment has at most 200 rows.
    manifest = json.loads(await object_io(spool) or b"{}")
    first_seq = int(manifest.get("first", 0))
    next_seq = int(manifest.get("next", 0))
    head: Row = (
        manifest.get("head") or (await recent(1) or [{"row_hash": "", "ts": 0}])[0]
    )
    ready()
    retry = time.monotonic()

    def segment(n: int) -> str:
        return spool + f".{n}.ndjson"

    def index(start: int, stop: int, tail: Row) -> bytes:
        if start == stop:
            return b""
        return json.dumps(
            {
                "first": start,
                "next": stop,
                "head": {"row_hash": tail["row_hash"], "ts": tail["ts"]},
            }
        ).encode()

    while True:
        if first_seq < next_seq and time.monotonic() >= retry:
            try:
                batch_rows = [
                    json.loads(x)
                    for x in (await object_io(segment(first_seq))).splitlines()
                ]
                if not batch_rows or any(
                    digest(x) != x["row_hash"] for x in batch_rows
                ):
                    raise ValueError("spool mismatch")
                db_head = await recent(1)
                if not db_head or db_head[0]["row_hash"] != batch_rows[-1]["row_hash"]:
                    if db_head and db_head[0]["row_hash"] != batch_rows[0]["prev_hash"]:
                        raise ValueError("chain mismatch")
                    await commit(batch_rows)
                await object_io(spool, index(first_seq + 1, next_seq, head))
                first_seq += 1
                await object_io(segment(first_seq - 1), b"")
                if queue.empty():
                    continue
            except Exception:
                retry = time.monotonic() + 1
        try:
            first = await asyncio.wait_for(queue.get(), 0.25)
        except TimeoutError:
            continue
        await asyncio.sleep(0.003)
        batch = [first] + [queue.get_nowait() for _ in range(min(199, queue.qsize()))]
        rows = []
        old = head
        try:
            for r, _ in batch:
                r.update(
                    prev_hash=head["row_hash"],
                    ts=max(head["ts"] + 1, int(time.time() * 1000)),
                )
                r["row_hash"] = digest(r)
                head = r
                rows.append(r)
            try:
                if first_seq < next_seq or any(r.get("shed", 0) >= 3 for r in rows):
                    raise ConnectionError
                await commit(rows)
            except Exception:
                if first_seq == next_seq:
                    retry = time.monotonic() + 1
                await object_io(
                    segment(next_seq),
                    b"".join(json.dumps(x).encode() + b"\n" for x in rows),
                )
                await object_io(spool, index(first_seq, next_seq + 1, head))
                next_seq += 1
            for r, f in batch:
                f.set_result(r)
        except Exception as exc:
            head = old
            for _, f in batch:
                f.set_exception(exc)
        finally:
            for _ in batch:
                queue.task_done()
