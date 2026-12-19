import os
import tempfile
import time
import uuid
from pathlib import Path

import psycopg
import pytest
from fastapi.testclient import TestClient

# Isolate test side effects even when launched from a provisioned deployment.
for key in [
    "AIHUB_API_KEY",
    "OPENROUTER_API_KEY",
    "GEMINI_API_KEY",
    "GROQ_API_KEY",
    "BLOB_URL",
    "REDIS_URL",
    "SLUICE_SECRET",
]:
    os.environ.pop(key, None)
if os.getenv("TEST_REDIS_URL"):
    os.environ["REDIS_URL"] = os.environ["TEST_REDIS_URL"]
if not os.getenv("DATABASE_URL"):
    for line in Path(".env").read_text().splitlines():
        if line.startswith("DATABASE_URL="):
            os.environ["DATABASE_URL"] = line.split("=", 1)[1].strip("\"'")
folder = tempfile.TemporaryDirectory()
os.environ["BLOB_DIR"] = folder.name
schema = "test_" + uuid.uuid4().hex


@pytest.fixture(scope="session")
def client():
    from api.main import app
    from api.store.pg import pool, query

    async def configure(c):
        await c.execute(
            psycopg.sql.SQL("SET search_path TO {}").format(
                psycopg.sql.Identifier(schema)
            )
        )
        await c.commit()

    pool._configure = configure
    with psycopg.connect(os.environ["DATABASE_URL"], autocommit=True) as db:
        name = psycopg.sql.Identifier(schema)
        db.execute(psycopg.sql.SQL("CREATE SCHEMA {}").format(name))
        try:
            with TestClient(app) as c:
                for _ in range(100):
                    if c.get("/readyz").is_success:
                        break
                    time.sleep(0.03)
                else:
                    raise TimeoutError("startup")
                assert (
                    c.portal.call(
                        query,
                        "select current_schema()",
                    )[0][0]
                    == schema
                )
                yield c
        finally:
            db.execute(psycopg.sql.SQL("DROP SCHEMA {} CASCADE").format(name))
