import json
import time
from typing import Any

from api.core import cusum, lsh, merkle, sketches

from . import redis

cms = sketches.TopK()
bf = sketches.Bloom()
hll = sketches.HyperLogLog()
previous = 0
drift: dict[str, float] = {}


async def note(r: dict[str, Any]) -> None:
    global bf, cms, hll, previous
    k = bytes.fromhex(r["k"])
    now = int(time.time())
    minute = now // 60
    day = now // 86400
    if previous // 60 != minute:
        cms = sketches.TopK()
    if previous // 3600 != now // 3600:
        bf = sketches.Bloom()
    if previous // 86400 != day:
        hll = sketches.HyperLogLog()
    previous = now
    cms.add(k, r["lpe_micros"])
    bf.add(k)
    hll.add(k)
    cusum.update(drift, int(bool(r.get("repair"))) - 0.02, 0.01, 5)
    await redis.mapping("csum:repair", {a: str(b) for a, b in drift.items()}, 3600)
    await redis.put(
        "rt:" + r["trace_id"],
        json.dumps({"tier": r["tier"], "verdict": r["verdict"]}).encode(),
        900,
    )
    if redis.client:
        await redis.client.pfadd(f"sk:hll:prompts:demo:{day}", k)
        await redis.client.expire(f"sk:hll:prompts:demo:{day}", 172800)
    else:
        await redis.put(f"sk:hll:prompts:demo:{day}", bytes(hll.data), 172800)
    await redis.put(f"sk:cms:lpe:demo:{minute}", cms.data.tobytes(), 600)
    await redis.put("sk:bf:keys:0", bytes(bf.data), 3600)


async def nominate(prompt: str, tier: str) -> None:
    for i, s in enumerate(lsh.bands(lsh.minhash([prompt]))):
        k = f"lsb:{i}:" + merkle.h(str(s).encode()).hex()
        if redis.client:
            await redis.client.sadd(k, tier)
            await redis.client.expire(k, 3600)
        else:
            await redis.put(k, tier.encode(), 3600)
