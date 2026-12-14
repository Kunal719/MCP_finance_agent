
import unittest

from mcp_hub.client.manager import MCPHubManager


class TestMCPHubManager(unittest.IsolatedAsyncioTestCase):

    async def test_connect_all(self):
        manager = MCPHubManager()

        try:
            results = await manager.connect_all()

            self.assertIn("budget", results)
            self.assertIn("expense", results)

            self.assertEqual(len(manager.get_connections()), 2)

            self.assertEqual(
                {connection["name"] for connection in manager.get_connections()},
                {"budget", "expense"},
            )

            # Verify Expense Tracker capabilities
            self.assertTrue(results["expense"]["tools"])

        finally:
            await manager.shutdown()


if __name__ == "__main__":
    unittest.main()
