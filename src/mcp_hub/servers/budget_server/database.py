
import os
from pathlib import Path

import aiosqlite


# Persistent database location
DATA_DIR = Path(
    os.getenv("MCP_HUB_DATA_DIR", Path.home() / ".mcp-hub")
)
DB_PATH = DATA_DIR / "budgets.db"


async def initialize_database() -> None:
    """Create the database and required tables if they don't exist."""

    DATA_DIR.mkdir(parents=True, exist_ok=True)

    async with aiosqlite.connect(DB_PATH) as db:
        await db.execute("""
            CREATE TABLE IF NOT EXISTS budgets (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                month TEXT NOT NULL,
                category TEXT NOT NULL,
                amount_paise INTEGER NOT NULL CHECK(amount_paise > 0),
                created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
                updated_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
                UNIQUE(month, category)
            )
        """)

        await db.commit()


async def get_connection() -> aiosqlite.Connection:
    """Create and return a database connection."""

    db = await aiosqlite.connect(DB_PATH)
    db.row_factory = aiosqlite.Row

    await db.execute("PRAGMA foreign_keys = ON")
    await db.execute("PRAGMA busy_timeout = 5000")

    return db