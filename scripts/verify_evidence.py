import asyncio
import sys
import uuid

from api.store import evidence, pg


async def main():
    await pg.pool.open()
    try:
        result = await evidence.verify(uuid.UUID(sys.argv[1]))
        print(result)
        return not result["verified"]
    finally:
        await pg.pool.close()


if __name__ == "__main__":
    sys.exit(asyncio.run(main()))
