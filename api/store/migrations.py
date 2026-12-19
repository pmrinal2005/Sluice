from hashlib import sha256
from pathlib import Path

from .pg import pool


async def migrate() -> None:
    async with pool.connection() as db:
        await db.execute("select pg_advisory_xact_lock(82231)")
        await db.execute(
            "create table if not exists sluice_versions(name text primary key,digest text)"
        )
        for path in sorted(Path("db/migrations").glob("*.sql")):
            sql = path.read_text()
            digest = sha256(sql.encode()).hexdigest()
            row = await (
                await db.execute(
                    "select digest from sluice_versions where name=%s", (path.name,)
                )
            ).fetchone()
            if row and row[0] != digest:
                raise ValueError("Migration drift")
            if not row or "partitions" in path.name:
                await db.execute(sql)
            if not row:
                await db.execute(
                    "insert into sluice_versions values(%s,%s)", (path.name, digest)
                )
