from array import array

from .merkle import h


class CountMin:
    def __init__(self) -> None:
        self.data = array("I", [0]) * 8192

    def add(self, key: bytes, n: int = 1) -> int:
        d = h(key)
        idx = [
            i * 2048 + int.from_bytes(d[i * 2 : i * 2 + 2], "big") % 2048
            for i in range(4)
        ]
        for j in idx:
            self.data[j] = min(2**32 - 1, self.data[j] + n)
        return min(self.data[j] for j in idx)


class HyperLogLog:
    def __init__(self) -> None:
        self.data = bytearray(16384)

    def add(self, key: bytes) -> None:
        d = int.from_bytes(h(key), "big")
        i = d % 16384
        self.data[i] = max(self.data[i], 115 - (d >> 14).bit_length())


class Bloom:
    def __init__(self) -> None:
        self.data = bytearray(131072)

    def add(self, key: bytes) -> bool:
        d = h(key)
        seen = True
        for j in range(4):
            i = int.from_bytes(d[j * 4 : j * 4 + 4], "big") % 1048576
            mask = 1 << (i % 8)
            seen = seen and bool(self.data[i // 8] & mask)
            self.data[i // 8] |= mask
        return seen


class TopK(CountMin):
    def __init__(self) -> None:
        super().__init__()
        self.top: dict[bytes, int] = {}

    def add(self, key: bytes, n: int = 1) -> int:
        v = super().add(key, n)
        self.top[key] = v
        if len(self.top) > 512:
            del self.top[min(self.top, key=self.top.__getitem__)]
        return v
