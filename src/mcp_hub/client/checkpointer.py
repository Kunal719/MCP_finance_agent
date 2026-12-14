
import os
import asyncio

from dotenv import load_dotenv
from psycopg_pool import AsyncConnectionPool
from langgraph.checkpoint.postgres.aio import AsyncPostgresSaver

load_dotenv()


async def test_checkpointer():
    postgres_uri = os.getenv("POSTGRES_URI")

    if not postgres_uri:
        raise RuntimeError("POSTGRES_URI is missing")

    async with AsyncConnectionPool(
        conninfo=postgres_uri,
        max_size=5,
        kwargs={"autocommit": True},
        open=False,
    ) as pool:

        checkpointer = AsyncPostgresSaver(pool)

        await checkpointer.setup()

        print("Async LangGraph PostgreSQL checkpointer initialized!")


if __name__ == "__main__":
    asyncio.run(test_checkpointer())
