import math
from array import array


def rescue_harm(x: array[float]) -> tuple[float, float]:
    return 1 / (1 + math.exp(3 - x[0] - x[6])), 1 / (1 + math.exp(2 + x[6]))
