import os
from pathlib import Path

import httpx

from api.settings import BLOB_URL

base = Path(os.getenv("BLOB_DIR", "/tmp/sluice-objects"))
http = httpx.AsyncClient(
    timeout=httpx.Timeout(12, connect=1, write=2, pool=0.5),
    limits=httpx.Limits(max_connections=8),
)


async def object_io(key: str, value: bytes | None = None) -> bytes:
    if ".." in key or key.startswith("/"):
        raise ValueError("invalid key")
    if BLOB_URL:
        r = await http.request(
            "PUT" if value is not None else "GET",
            BLOB_URL + "/" + key,
            headers={"Authorization": "Bearer " + os.getenv("BLOB_TOKEN", "")},
            content=value,
        )
        if r.status_code == 404 and value is None:
            return b""
        return r.raise_for_status().content
    p = base / key
    if value is not None:
        p.parent.mkdir(parents=True, exist_ok=True)
        tmp = p.with_suffix(".part")
        tmp.write_bytes(value)
        tmp.replace(p)
        return b""
    return p.read_bytes() if p.exists() else b""
