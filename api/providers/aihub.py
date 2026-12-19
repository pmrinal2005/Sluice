import json
import os
import re
import time
from collections import defaultdict, deque

import httpx

from api.settings import LIVE_BUDGET_TOKENS_PER_DAY
from api.store import redis
from api.store.blob import http


class Limited(Exception):
    pass


class Breaker:
    def __init__(self):
        self.samples = deque(maxlen=2048)
        self.opened = 0
        self.probes = 0
        self.success = 0
        self.headroom = {}

    def admit(self, n):
        now = time.monotonic()
        if self.opened:
            if now - self.opened < 15 or self.probes >= 2:
                return False
            self.probes += 1
        for key, need in [("tokens", n), ("requests", 1)]:
            if key in self.headroom:
                v, t = self.headroom[key]
                if now < t and v < need:
                    return False
                self.headroom[key] = v - need, t
        return True

    def observe(self, status, headers):
        now = time.monotonic()
        self.samples.append((now, status))
        while self.samples[0][0] < now - 20:
            self.samples.popleft()
        for key in ["tokens", "requests"]:
            left = headers.get("x-ratelimit-remaining-" + key)
            reset = headers.get("x-ratelimit-reset-" + key, "")
            if left is not None:
                duration = sum(
                    float(n) * {"s": 1, "ms": 0.001, "m": 60, "h": 3600}[u]
                    for n, u in re.findall(r"(\d+(?:\.\d+)?)(ms|[smh])", reset)
                )
                self.headroom[key] = int(left), now + (duration or 60)
        if self.opened and status < 400:
            self.success += 1
            if self.success >= 2:
                self.opened = 0
                self.samples.clear()
            return
        n = len(self.samples)
        if self.opened or (
            n >= 10
            and (
                sum(s == 429 for _, s in self.samples) > 0.2 * n
                or sum(s >= 500 for _, s in self.samples) > 0.3 * n
            )
        ):
            self.opened = now
            self.probes = self.success = 0


breakers = defaultdict(Breaker)


async def call(name, url, key, body):
    now = int(time.time())
    tokens = len(json.dumps(body).encode()) + body["max_tokens"] + 64
    br = breakers[name]
    if not br.admit(tokens) or not await redis.reserve(
        "budget:demo:" + str(now // 86400), tokens, LIVE_BUDGET_TOKENS_PER_DAY
    ):
        raise Limited
    await redis.reserve(f"rl:{name}:{now // 60}", tokens, 10**10, 61)
    try:
        r = await http.post(
            url,
            json=body,
            headers={
                "Authorization": "Bearer " + key,
                "x-goog-api-client": "sluice-oai/2.0",
            },
        )
    except httpx.HTTPError:
        br.observe(503, {})
        raise Limited
    br.observe(r.status_code, r.headers)
    await redis.mapping("brk:" + name, {"open": str(br.opened)}, 120)
    if br.headroom:
        await redis.mapping(
            f"rl:{name}:headroom", {k: str(v) for k, v in br.headroom.items()}, 120
        )
    if r.status_code >= 400:
        raise Limited
    try:
        msg = r.json()["choices"][0]["message"]
        if msg.get("tool_calls"):
            raise Limited
        return str(msg["content"])
    except (ValueError, KeyError, IndexError, TypeError):
        raise Limited


async def triage(allowed):
    url = os.getenv("AIHUB_TRIAGE_URL")
    day = int(time.time()) // 86400
    k = f"selfexamine:demo:{day}"
    if not url or os.getenv("ENABLE_TRIAGE") != "1":
        return allowed
    await redis.reserve(k + ":calls", 1, 10**10)
    if int(await redis.get(k + ":calls")) % 1000:
        return allowed
    body = {
        "model": os.getenv("TRIAGE_MODEL", "triage"),
        "messages": [
            {
                "role": "user",
                "content": "Select a subset of indices as JSON array from "
                + str(len(allowed))
                + " items",
            }
        ],
        "temperature": 0,
        "max_tokens": 24,
    }
    if not await redis.reserve(k, len(json.dumps(body)) + 88, 2000):
        return allowed
    try:
        ids = json.loads(await call("Triage", url, os.environ["AIHUB_API_KEY"], body))
        return [v for i, v in enumerate(allowed) if i in ids]
    except (Limited, ValueError, TypeError, KeyError):
        return []
