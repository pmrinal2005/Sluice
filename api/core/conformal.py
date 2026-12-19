import math


def threshold(scores: list[float], eps: float) -> float:
    i = math.ceil((len(scores) + 1) * (1 - eps))
    return sorted(scores)[i - 1] if 0 < i <= len(scores) else math.inf


def calibrated(scores: list[float], y: list[int], eps: float) -> float:
    return threshold([-s for s, a in zip(scores, y) if a], eps)
