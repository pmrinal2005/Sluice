from functools import lru_cache
from hashlib import blake2b


@lru_cache(8000)
def pair(a: bytes, b: bytes) -> bytes:
    return h(b"\x02" + a + b)


def h(data: bytes) -> bytes:
    return blake2b(data, digest_size=16).digest()


def merkle_root(leaves: list[bytes]) -> bytes:
    while len(leaves) > 1:
        if len(leaves) % 2:
            leaves = leaves + [leaves[-1]]
        leaves = [pair(leaves[i], leaves[i + 1]) for i in range(0, len(leaves), 2)]
    return leaves[0] if leaves else h(b"")


def request_key(
    root: bytes,
    slots: bytes,
    pii_digest: bytes,
    model: bytes,
    params: bytes,
    tools: bytes,
    tenant: bytes,
) -> bytes:
    return h(b"\x04" + root + slots + pii_digest + model + params + tools + tenant)
