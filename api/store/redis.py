from time import monotonic
from typing import Any, cast

from redis.asyncio import BlockingConnectionPool, Redis

from api.settings import REDIS_URL

client = (
    Redis(
        connection_pool=BlockingConnectionPool.from_url(
            REDIS_URL,
            max_connections=8,
            timeout=0.3,
            socket_timeout=0.3,
            socket_connect_timeout=0.3,
        )
    )
    if REDIS_URL
    else None
)
mem: dict[str, tuple[float, bytes]] = {}


async def get(k: str) -> bytes | None:
    if client:
        v = await client.get(k)
        return v.encode() if isinstance(v, str) else v
    t, v = mem.get(k, (0, b""))
    return v if t > monotonic() else None


async def put(k: str, v: bytes, ttl: int, nx: bool = False) -> bool:
    if client:
        return bool(await client.set(k, v, px=ttl * 1000, nx=nx))
    if nx and await get(k) is not None:
        return False
    if len(mem) >= 10000:
        mem.pop(next(iter(mem)))
    mem[k] = (monotonic() + ttl, v)
    return True


async def reserve(k: str, n: int, limit: int, ttl: int = 129600) -> bool:
    if client:
        return bool(
            await client.eval(
                "local v=tonumber(redis.call('get',KEYS[1]) or 0)+tonumber(ARGV[1]);if v>tonumber(ARGV[2]) then return 0 end;redis.call('set',KEYS[1],v,'EX',ARGV[3]);return 1",
                1,
                k,
                n,
                limit,
                ttl,
            )
        )
    v = int(await get(k) or b"0") + n
    return v <= limit and await put(k, str(v).encode(), ttl)


async def unlock(k: str, owner: bytes) -> None:
    if client:
        await client.eval(
            "if redis.call('GET',KEYS[1])==ARGV[1] then redis.call('DEL',KEYS[1]);redis.call('PUBLISH',KEYS[2],1) end",
            2,
            k,
            k.replace("sf:", "sf:done:"),
            owner,
        )
    elif await get(k) == owner:
        mem.pop(k, None)


async def mapping(k: str, d: dict[str, str], ttl: int) -> None:
    import json

    if client:
        await client.hset(k, mapping=cast(Any, d))
        await client.expire(k, ttl)
    else:
        await put(k, json.dumps(d).encode(), ttl)
