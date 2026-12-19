from hashlib import blake2b


def node_hash(
    parent: bytes, seq: int, event_type: str, args_digest: bytes, out_digest: bytes
) -> bytes:
    return blake2b(
        event_type.encode() + args_digest + out_digest + parent + seq.to_bytes(8, "big")
    ).digest()
