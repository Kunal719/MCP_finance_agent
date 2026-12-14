import sqlite3
from pathlib import Path

paths = [
    Path.home() / ".mcp-hub" / "budgets.db",
    Path(r"D:\MCPData\Budget\budgets.db"),
]

for path in paths:
    print(f"\nDatabase: {path}")
    print(f"Exists: {path.exists()}")

    if not path.exists():
        continue

    with sqlite3.connect(path) as conn:
        rows = conn.execute("""
            SELECT month, category, amount_paise
            FROM budgets
            ORDER BY month, category
        """).fetchall()

        for month, category, amount_paise in rows:
            print(f"{month} | {category} | ₹{amount_paise / 100:.2f}")

        print(f"Total records: {len(rows)}")