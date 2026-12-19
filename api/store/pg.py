from typing import Any

from psycopg_pool import AsyncConnectionPool

from api.settings import DATABASE_URL

pool = AsyncConnectionPool(
    DATABASE_URL,
    min_size=1,
    max_size=4,
    open=False,
    timeout=1.5,
    kwargs={
        "options": "-c statement_timeout=1500 -c lock_timeout=300 -c idle_in_transaction_session_timeout=5000"
    },
)


async def query(sql: str, args: tuple[Any, ...] = ()) -> list[tuple[Any, ...]]:
    async with pool.connection() as con:
        cur = await con.execute(sql, args)
        return await cur.fetchall() if cur.description else []
