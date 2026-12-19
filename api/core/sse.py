import asyncio
import json
from typing import Any, AsyncIterator


async def events(run: dict[str, Any]) -> AsyncIterator[str]:
    last = -1
    while True:
        if last != run["t"] or run.get("done"):
            yield "data: " + json.dumps(run, separators=(",", ":")) + "\n\n"
            last = run["t"]
        if run.get("done"):
            break
        await asyncio.sleep(0.12)
