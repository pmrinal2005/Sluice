from time import monotonic
from typing import Any

stage = 0
changed = -30.0


def level(signals: dict[str, Any]) -> int:
    global stage, changed
    t = signals.get("now", monotonic())
    rss = signals.get("rss", 0)
    target = (
        4
        if rss > 240 or signals.get("pg_down")
        else 3
        if rss > 220 or signals.get("limited")
        else 2
        if signals.get("breaker_seconds", 0) > 10
        or signals.get("rate_seconds", 0) >= 60
        else 1
        if rss > 180 or signals.get("slow_seconds", 0) >= 30
        else 0
    )
    if signals.get("pg_down"):
        stage = 4
        changed = t
    elif t - changed >= 30 and target != stage:
        stage += 1 if target > stage else -1
        changed = t
    return stage
