from fastapi import APIRouter
from fastapi.responses import JSONResponse, PlainTextResponse

from api.observability.metrics import render
from api.store import pg, redis

router = APIRouter()
state = dict(model=False, migration=False)


@router.get("/healthz")
async def health():
    return {"ok": True}


@router.get("/readyz")
async def ready():
    status = dict(state, postgres=False, redis=False)
    if not all(state.values()):
        return JSONResponse(status, 503)
    try:
        status["postgres"] = bool(await pg.query("select 1"))
    except Exception:
        pass
    try:
        status["redis"] = not redis.client or bool(await redis.client.ping())
    except Exception:
        pass
    return JSONResponse(status, 200 if all(status.values()) else 503)


@router.get("/metrics")
async def metrics():
    return PlainTextResponse(render())
