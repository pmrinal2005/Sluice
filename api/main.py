import asyncio
import os
import signal
import time
from contextlib import asynccontextmanager

from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse
from fastapi.staticfiles import StaticFiles

from api.core.dual import update_mu
from api.core.gbdt import load
from api.observability.logs import event
from api.observability.metrics import stats
from api.routes import (
    admin,
    complete,
    guard,
    health,
    ops,
    policies,
    simulate,
    wellknown,
)
from api.settings import BODY_LIMIT, MAX_INFLIGHT
from api.store import ledger, migrations, pg, redis

boot = time.monotonic()


async def watch():
    last = time.monotonic()
    while True:
        await asyncio.sleep(2)
        try:
            await pg.query("select 1")
            complete.pg_down = False
        except Exception:
            complete.pg_down = True
        if time.monotonic() - last >= 30:
            last = time.monotonic()
            complete.mu = update_mu(
                complete.mu,
                complete.cost_ewma,
                float(os.getenv("SLUICE_COST_TARGET", "10")),
                0.1,
            )
            event("shadow_price", mu=complete.mu)
            try:
                await redis.put("mu:demo", str(complete.mu).encode(), 86400)
            except Exception:
                event("redis_unavailable")
        if (
            os.getenv("SLUICE_PREVIEW_PARENT")
            and str(os.getppid()) != os.environ["SLUICE_PREVIEW_PARENT"]
        ):
            os.kill(os.getpid(), signal.SIGTERM)
            return


async def initialize():
    while True:
        try:
            complete.heads = load("models/cascade-v1/model.json")
            health.state["model"] = True
            await migrations.migrate()
            await policies.init()

            def ready():
                health.state["migration"] = True
                stats["cold_start_ms"] = round((time.monotonic() - boot) * 1000)

            await ledger.writer(ready)
        except Exception as e:
            health.state["migration"] = False
            event("startup_unavailable", error=type(e).__name__)
            await asyncio.sleep(1)


@asynccontextmanager
async def lifespan(app):
    await pg.pool.open()
    monitor = asyncio.create_task(watch())
    task = asyncio.create_task(initialize())
    try:
        yield
    finally:
        health.state["migration"] = False
        try:
            await asyncio.wait_for(ledger.queue.join(), 4)
        finally:
            monitor.cancel()
            task.cancel()
            await asyncio.gather(task, monitor, return_exceptions=True)
            await pg.pool.close()


app = FastAPI(lifespan=lifespan)
slots = asyncio.Semaphore(MAX_INFLIGHT)


@app.middleware("http")
async def bounded(request: Request, call_next):
    if (
        request.url.path.startswith(("/v1/", "/api/ops/", "/simulate/", "/api/demo/"))
        and not health.state["migration"]
    ):
        return JSONResponse({"error": "warming_up"}, 503, headers={"Retry-After": "1"})
    if request.method != "POST":
        return await call_next(request)
    async with slots:
        body = bytearray()
        async for data in request.stream():
            body.extend(data)
            if len(body) > BODY_LIMIT:
                return JSONResponse({"error": "body_limit"}, 413)
        request._body = bytes(body)
        return await call_next(request)


for module in [health, wellknown, complete, policies, guard, admin, ops, simulate]:
    app.include_router(module.router)
app.mount("/", StaticFiles(directory="web/dist", html=True, check_dir=False))
