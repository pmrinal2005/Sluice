def update(state: dict[str, float], x: float, k: float, h: float) -> dict[str, float]:
    state["sum"] = max(0, state.get("sum", 0) + x - k)
    state["limit"] = h
    return state


def alarm(state: dict[str, float]) -> bool:
    return state.get("sum", 0) > state.get("limit", 5)
