"""HTTP canary audit. No user-provided store or provider is contacted except scratch PG."""

import json
import subprocess
import sys
from collections import Counter

import zstandard
from psycopg import sql

if __name__ == "__main__" and not __package__:
    import sys
    from pathlib import Path

    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from scripts.scratch import exercise_pii, replay, samples, scratch


def main():
    checked = Counter()

    def scan(surface, data):
        for kind, value in samples.items():
            if value.encode() in data or value.replace(" ", "").encode() in data:
                raise RuntimeError(f"{kind} leaked to {surface}")
        checked[surface] += 1

    with scratch() as s:
        exercise_pii(s)
        run = replay(s, n=50)
        i = (
            s.http.post("/api/ops/evidence", json={"id": run})
            .raise_for_status()
            .json()["id"]
        )
        proof = s.http.get(f"/api/ops/evidence/{i}/verify").raise_for_status().json()
        assert proof == {"verified": True, "checked_files": 6}
        result = subprocess.check_output(
            [sys.executable, "-m", "scripts.verify_evidence", i], env=s.env
        )
        assert json.loads(result) == proof
        log = s.log.read_bytes()
        assert log.count(b'"kind": "completion"') == 10
        scan("logs", log)
        metrics = s.http.get("/metrics").raise_for_status().content
        assert b"sluice_requests_total 10" in metrics
        scan("metrics", metrics)
        for key in s.redis.scan_iter():
            scan("redis_keys", key)
            kind = s.redis.type(key)
            if kind == b"string":
                scan("redis_values", s.redis.get(key))
            elif kind == b"set":
                for v in s.redis.sscan_iter(key):
                    scan("redis_values", v)
            elif kind == b"hash":
                for k, v in s.redis.hgetall(key).items():
                    scan("redis_values", k)
                    scan("redis_values", v)
            else:
                raise RuntimeError("unsupported Redis type: " + kind.decode())
        assert len(list(s.redis.scan_iter("memo:*"))) >= 10
        for (table,) in s.db.execute(
            "select tablename from pg_tables where schemaname=current_schema()"
        ):
            for row in s.db.execute(
                sql.SQL("select * from {}").format(sql.Identifier(table))
            ):
                for value in row:
                    scan(
                        "postgres_fields",
                        value if isinstance(value, bytes) else str(value).encode(),
                    )
        for f in s.objects.glob(f"**/{i}/*"):
            data = f.read_bytes()
            if f.suffix == ".zst":
                data = zstandard.ZstdDecompressor().decompress(data)
                assert data
            scan("bundle_files", data)
        assert checked["bundle_files"] == 6 and checked["postgres_fields"] > 0
        print("10 classes, zero canary matches", dict(checked))


if __name__ == "__main__":
    main()
