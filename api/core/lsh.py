from .merkle import h


def minhash(segs: list[str]) -> list[int]:
    words = " ".join(segs).split()[:256]
    x = [
        int.from_bytes(h(" ".join(words[i : i + 3]).encode())[:4], "big")
        for i in range(len(words))
    ] or [0]
    return [
        min(((i * 2 + 1) * v + i * 2654435761) % 4294967291 for v in x)
        for i in range(128)
    ]


def bands(h: list[int], k: int = 128, b: int = 16, r: int = 8) -> list[tuple[int, ...]]:
    if len(h) != k or b * r != k:
        raise ValueError
    return [tuple(h[i : i + r]) for i in range(0, k, r)]
