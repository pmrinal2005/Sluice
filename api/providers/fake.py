import asyncio
import json
import random
from math import log


def latency(tier, rng):
    p, q = {"memo": (5, 22), "T1": (350, 950), "T2": (850, 2100), "T3": (1600, 4200)}[
        tier
    ]
    return max(1, int(rng.lognormvariate(log(p), log(q / p) / 1.645)))


async def complete(tier, prompt, schema, limit, tools):
    await asyncio.sleep(latency(tier, random.Random(prompt + tier)) / 1000)

    def synth(s):
        if "enum" in s:
            return s["enum"][0]
        if s.get("type") == "object":
            return {k: synth(v) for k, v in s.get("properties", {}).items()}
        return {"integer": 1, "number": 1, "boolean": True, "array": []}.get(
            s.get("type"), prompt
        )

    return json.dumps(synth(schema), ensure_ascii=False) if schema else prompt
