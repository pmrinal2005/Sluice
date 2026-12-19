import uuid
from array import array

from fastapi import APIRouter

from api.core import contracts, shed
from api.providers.aihub import breakers
from api.routes import guard, policies, simulate
from api.store import evidence, ledger, pg, telemetry

router = APIRouter()


@router.get("/api/ops/events")
async def events(kind: str = ""):
    rows = await ledger.recent(100)
    return [r for r in rows if not kind or r["verdict"] == kind][:25]


@router.get("/api/ops/rules")
async def rules():
    return await policies.listing()


@router.get("/api/ops/drift")
async def drift():
    return telemetry.drift


@router.get("/api/demo/traffic")
async def demo(n: int = 25):
    for i in range(min(max(n, 1), 100)):
        await guard.audit(
            {"tool": "sql", "sql": "DROP TABLE demo" if i % 5 == 0 else "SELECT 1"},
            True,
        )
    return await events()


@router.get("/api/ops/summary")
async def summary(minutes: int = 60):
    minutes = max(1, min(minutes, 1440))
    rows = await ledger.recent(500)
    details = {
        i: dict(state=s, to=t, us=u)
        for i, s, t, u in await pg.query(
            "select trace_id::text,state_from,state_to,elapsed_us from contract_events where trace_id::text=any(%s)",
            ([r["trace_id"] for r in rows[:15]],),
        )
    }
    for row in rows[:15]:
        row.update(details.get(row["trace_id"], {}))
    traffic = [[0, 0] for _ in range(60)]
    for bucket, total, hits in await pg.query(
        "select floor(extract(epoch from (now()-ts))/%s)::int,count(*),count(*) filter(where tier='memo') from request_ledger where ts>now()-(%s*interval '1 minute') group by 1",
        (minutes, minutes),
    ):
        traffic[max(0, min(59, 59 - bucket))] = [total, hits]
    sample = contracts.Table(
        array("i", [-1]) * 4096,
        {
            k: i
            for i, k in enumerate(["llm:call", "guard:verdict", "ret:ok", "ret:error"])
        },
    )
    for i, offset in enumerate([0, 65, 130, 131]):
        sample.data[offset] = i + 1
    table = next(reversed(policies.tables.values()), sample)
    result = await pg.query(
        "select tier,count(*),sum(lpe_micros),percentile_disc(.95) within group(order by latency_ms) from request_ledger where ts>now()-(%s * interval '1 minute') group by tier",
        (minutes,),
    )
    pii = await pg.query("select class,sum(count)::int from pii_events group by class")
    bundles = await pg.query(
        "select id from evidence_bundles order by ts desc limit 12"
    )
    return dict(
        today=(
            await pg.query(
                "select coalesce(sum(lpe_micros),0)::bigint from request_ledger where ts>=current_date and tenant='demo'"
            )
        )[0][0],
        transitions=table.transitions(),
        firings=await pg.query(
            "select rule_id,verdict,count(*) from rule_firings where tenant='demo' group by 1,2 order by 3 desc limit 8"
        ),
        traffic=traffic,
        mode="modeled",
        live=result,
        packs=await policies.listing(),
        breakers={k: bool(v.opened) for k, v in breakers.items()},
        drift=telemetry.drift,
        shed=shed.stage,
        events=rows[:15],
        chain=evidence.verify_chain(rows[::-1]),
        pii=dict(pii),
        bundles=[b[0] for b in bundles],
    )


@router.post("/api/ops/evidence")
async def export(p: dict):
    return {
        "id": await evidence.export(
            await simulate.report(uuid.UUID(p["id"])) if p.get("id") else {}
        )
    }


@router.get("/api/ops/evidence/{id}/verify")
async def verify(id: uuid.UUID):
    return await evidence.verify(id)
