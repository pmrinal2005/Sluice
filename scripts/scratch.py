"""Disposable real HTTP service. Never inherit provider or managed store credentials."""

import json
import os
import socket
import subprocess
import sys
import tempfile
import time
import uuid
from contextlib import contextmanager
from pathlib import Path
from types import SimpleNamespace

import httpx
import psycopg
import redis
from psycopg import sql


def serve():
    import uvicorn

    from api.main import app
    from api.store.pg import pool

    isolate(pool)
    uvicorn.run(app, fd=int(sys.argv[1]), loop="asyncio", http="h11", access_log=False)


def isolate(pool):
    schema = os.environ["SCRATCH_SCHEMA"]

    async def configure(c):
        await c.execute(sql.SQL("SET search_path TO {}").format(sql.Identifier(schema)))
        assert (await (await c.execute("select current_schema()")).fetchone())[
            0
        ] == schema
        await c.commit()

    pool._configure = configure


@contextmanager
def process(cmd, **kw):
    p = subprocess.Popen(cmd, **kw)
    try:
        yield p
    finally:
        start = time.monotonic()
        p.terminate()
        try:
            p.wait(5)
        except subprocess.TimeoutExpired:
            p.kill()
            p.wait()
            raise
        if "scripts.scratch" in cmd:
            print("HTTP drain seconds", round(time.monotonic() - start, 3))


@contextmanager
def scratch():
    if "DATABASE_URL" not in os.environ:
        line = next(
            x
            for x in Path(".env").read_text().splitlines()
            if x.startswith("DATABASE_URL=")
        )
        os.environ["DATABASE_URL"] = line.split("=", 1)[1].strip("\"'")
    name = "p3_" + uuid.uuid4().hex
    ident = sql.Identifier(name)
    with (
        tempfile.TemporaryDirectory() as folder,
        psycopg.connect(os.environ["DATABASE_URL"], autocommit=True) as db,
        socket.socket() as sock,
    ):
        root = Path(folder)
        sock.bind(("127.0.0.1", 0))
        sock.listen()
        base = "http://127.0.0.1:" + str(sock.getsockname()[1])
        path = str(root / "redis.sock")
        log = root / "service.log"
        env = {k: os.environ[k] for k in ("PATH", "DATABASE_URL")}
        env.update(
            SCRATCH_SCHEMA=name,
            BLOB_DIR=str(root / "objects"),
            REDIS_URL="unix://" + path,
            MALLOC_ARENA_MAX="2",
        )
        db.execute(sql.SQL("CREATE SCHEMA {}").format(ident))
        try:
            db.execute(sql.SQL("SET search_path TO {}").format(ident))
            assert db.execute("select current_schema()").fetchone() == (name,)
            with (
                process(
                    [
                        "redis-server",
                        "--port",
                        "0",
                        "--unixsocket",
                        path,
                        "--save",
                        "",
                        "--appendonly",
                        "no",
                    ],
                    cwd=folder,
                    stdout=subprocess.DEVNULL,
                ),
                log.open("wb") as out,
                httpx.Client(base_url=base, timeout=30, trust_env=False) as client,
            ):
                start = time.monotonic()
                with process(
                    [sys.executable, "-m", "scripts.scratch", str(sock.fileno())],
                    pass_fds=(sock.fileno(),),
                    env=env,
                    stdout=out,
                    stderr=out,
                ) as p:
                    for endpoint in ("healthz", "readyz"):
                        for _ in range(150):
                            if p.poll() is not None:
                                raise RuntimeError("isolated server exited")
                            try:
                                if client.get("/" + endpoint, timeout=0.2).is_success:
                                    break
                            except httpx.HTTPError:
                                pass
                            time.sleep(0.025)
                        else:
                            raise TimeoutError(endpoint)
                        print(endpoint, round(time.monotonic() - start, 3), "seconds")
                    assert db.execute(
                        "select count(*) from request_ledger"
                    ).fetchone() == (0,)
                    yield SimpleNamespace(
                        db=db,
                        http=client,
                        log=log,
                        env=env,
                        redis=redis.Redis.from_url(env["REDIS_URL"]),
                        objects=root / "objects",
                    )
        finally:
            db.execute(sql.SQL("DROP SCHEMA {} CASCADE").format(ident))


def replay(s, mode="replay", n=1000):
    run = (
        s.http.post("/simulate/" + mode, json={"n": n, "seed": 42})
        .raise_for_status()
        .json()["id"]
    )
    url = "/simulate/runs/" + run
    stream = s.http.get(url + "/stream").raise_for_status()
    assert (
        "text/event-stream" in stream.headers["content-type"] and "data:" in stream.text
    )
    report = s.http.get(url + "/report").raise_for_status().json()
    assert report["done"] and not report.get("failed") and not report["errors"]
    return run


def rows(db):
    from api.store import ledger

    return [
        dict(zip(ledger.fields + ["prev_hash", "row_hash"], r, strict=True))
        for r in db.execute(ledger.select).fetchall()[::-1]
    ]


samples = dict(
    zip(
        "EMAIL PHONE_IN PAN_IND AADHAAR IFSC UPI_VPA CARD IPV4 DOB API_KEY".split(),
        [
            "canary@example.org",
            "+91 9876543210",
            "ABCDE1234F",
            "2345 6789 0124",
            "HDFC0001234",
            "canary@upi",
            "4111111111111111",
            "192.0.2.123",
            "12/12/1990",
            "sk-test987654321ABC",
        ],
        strict=True,
    )
)


def exercise_pii(s):
    for value in samples.values():
        body = {
            "prompt": "Echo " + value,
            "schema": {"type": "string"},
            "temperature": 0,
            "model_snapshot_id": "fake-v1",
        }
        r = s.http.post("/v1/complete", json=body).raise_for_status().json()
        assert r["output"] == body["prompt"]
    counts = dict(
        s.db.execute("select class,sum(count) from pii_events group by class")
    )
    assert set(counts) == set(samples), json.dumps(sorted(counts))


if __name__ == "__main__":
    serve()
