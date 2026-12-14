
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory

from mcp_hub.servers.budget_server import database
from mcp_hub.servers.budget_server.budget_service import BudgetService


class TestBudgetService(unittest.IsolatedAsyncioTestCase):

    async def asyncSetUp(self):
        self.temp_dir = TemporaryDirectory()
        self.temp_path = Path(self.temp_dir.name)

        # Isolate each test from the real database
        self.original_db_path = database.DB_PATH
        self.original_data_dir = database.DATA_DIR

        database.DB_PATH = self.temp_path / "test_budgets.db"
        database.DATA_DIR = self.temp_path

        await database.initialize_database()

        self.service = BudgetService()
        self.month = "2026-11"

    async def asyncTearDown(self):
        database.DB_PATH = self.original_db_path
        database.DATA_DIR = self.original_data_dir

        self.temp_dir.cleanup()

    async def test_create_budget(self):
        result = await self.service.create_budget(
            self.month, "Food & Dining", 8000
        )

        self.assertEqual(result["category"], "Food & Dining")
        self.assertEqual(result["amount"], 8000.0)
        self.assertEqual(result["currency"], "INR")
        self.assertIn("id", result)

    async def test_get_budgets(self):
        await self.service.create_budget(
            self.month, "Food & Dining", 8000
        )

        await self.service.create_budget(
            self.month, "Transportation", 3000
        )

        budgets = await self.service.get_budgets(self.month)

        self.assertEqual(len(budgets), 2)

        categories = [b["category"] for b in budgets]

        self.assertIn("Food & Dining", categories)
        self.assertIn("Transportation", categories)

    async def test_update_budget(self):
        budget = await self.service.create_budget(
            self.month, "Food & Dining", 8000
        )

        result = await self.service.update_budget(
            budget["id"], 10000
        )

        self.assertEqual(result["updated_amount"], 10000.0)

        budgets = await self.service.get_budgets(self.month)

        self.assertEqual(budgets[0]["amount"], 10000.0)

    async def test_delete_budget(self):
        budget = await self.service.create_budget(
            self.month, "Food & Dining", 8000
        )

        result = await self.service.delete_budget(budget["id"])

        self.assertEqual(result["status"], "success")

        budgets = await self.service.get_budgets(self.month)

        self.assertEqual(len(budgets), 0)

    async def test_duplicate_budget_rejected(self):
        await self.service.create_budget(
            self.month, "Food & Dining", 8000
        )

        with self.assertRaises(ValueError):
            await self.service.create_budget(
                self.month, "Food & Dining", 10000
            )

    async def test_invalid_amount_rejected(self):
        with self.assertRaises(ValueError):
            await self.service.create_budget(
                self.month, "Food & Dining", -500
            )

        with self.assertRaises(ValueError):
            await self.service.create_budget(
                self.month, "Food & Dining", 100.123
            )

    async def test_invalid_month_rejected(self):
        with self.assertRaises(ValueError):
            await self.service.create_budget(
                "2026-13", "Food & Dining", 8000
            )

    async def test_update_nonexistent_budget(self):
        with self.assertRaises(ValueError):
            await self.service.update_budget(999, 5000)

    async def test_analyze_budgets(self):
        await self.service.create_budget(
            self.month, "Food & Dining", 8000
        )

        await self.service.create_budget(
            self.month, "Transportation", 3000
        )

        result = await self.service.analyze_budgets(
            self.month,
            {
                "Food & Dining": 7000,
                "Transportation": 3500,
                "Shopping": 1000,
            },
        )

        self.assertEqual(result["total_budget"], 11000.0)
        self.assertEqual(result["total_spent"], 11500.0)
        self.assertEqual(result["remaining"], -500.0)

        categories = {
            item["category"]: item
            for item in result["categories"]
        }

        self.assertEqual(
            categories["Food & Dining"]["status"],
            "warning",
        )

        self.assertEqual(
            categories["Transportation"]["status"],
            "overspent",
        )

        self.assertEqual(
            categories["Shopping"]["status"],
            "unbudgeted",
        )


if __name__ == "__main__":
    unittest.main()