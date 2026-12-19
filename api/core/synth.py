import random
from collections.abc import Iterator


def generate(
    n: int = 60000, seed: int = 42
) -> Iterator[tuple[list[float], int, int, int]]:
    rng = random.Random(seed)
    for i in range(n):
        a = i % 40
        d = rng.betavariate(2 + a % 4, 2 + a % 3)
        x = [rng.random() for _ in range(24)]
        x[0] = round(3 + 5 * d + rng.gauss(0, 0.14), 5)
        x[2] = float(1 + a % 8)
        x[6] = round(d + rng.gauss(0, 0.05), 5)
        y1 = int((d < 0.48) != (rng.random() < 0.08))
        y2 = int((d < 0.72) != (rng.random() < 0.08))
        yield x, y1, y2, int(y1 and not y2)
