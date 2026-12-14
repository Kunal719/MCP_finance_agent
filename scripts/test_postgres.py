
import asyncio
import selectors
import os

from dotenv import load_dotenv
from psycopg import AsyncConnection

load_dotenv()


async def main():
    postgres_uri = os.getenv("POSTGRES_URI")

    if not postgres_uri:
        raise RuntimeError("POSTGRES_URI is missing from .env")

    async with await AsyncConnection.connect(postgres_uri) as conn:
        async with conn.cursor() as cur:
            await cur.execute("SELECT version()")
            result = await cur.fetchone()

            print("PostgreSQL connection successful!")
            print(result[0])


if __name__ == "__main__":
    asyncio.run(
        main(),
        loop_factory=lambda: asyncio.SelectorEventLoop(
            selectors.SelectSelector()
        ),
    )


