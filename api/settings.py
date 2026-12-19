import json
import os
import secrets
from pathlib import Path

MAX_INFLIGHT = 24
BODY_LIMIT = 256 * 1024
LIVE_BUDGET_TOKENS_PER_DAY = 150000
DATABASE_URL = os.environ["DATABASE_URL"]
REDIS_URL = os.getenv("REDIS_URL")
BLOB_URL = os.getenv("BLOB_URL", "").rstrip("/")


def signing_key() -> bytes:
    if os.getenv("SLUICE_SECRET"):
        return os.environ["SLUICE_SECRET"].encode()
    if BLOB_URL:
        raise RuntimeError("SLUICE_SECRET required with managed Blob")
    directory = Path(os.getenv("BLOB_DIR", "/tmp/sluice-objects"))
    directory.mkdir(mode=0o700, parents=True, exist_ok=True)
    path = directory / ".local-key"
    try:
        with os.fdopen(
            os.open(path, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600), "wb"
        ) as f:
            f.write(secrets.token_bytes(32))
    except FileExistsError:
        pass
    key = path.read_bytes()
    if len(key) != 32:
        raise RuntimeError("invalid local signing key")
    return key


SECRET = signing_key()
MODELS = json.loads(Path("providers.json").read_text())
PRICES = json.loads(Path("prices.json").read_text())
