import asyncio
import json
import os
import sys
import uuid

if __name__ == "__main__" and not __package__:
    import sys
    from pathlib import Path

    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from api.store import evidence, pg


async def main():
    if os.getenv("SCRATCH_SCHEMA"):
        from scripts.scratch import isolate

        isolate(pg.pool)
    await pg.pool.open()
    try:
        result = await evidence.verify(uuid.UUID(sys.argv[1]))
        print(json.dumps(result))
        return not result["verified"]
    finally:
        await pg.pool.close()


if __name__ == "__main__":
    sys.exit(asyncio.run(main()))
