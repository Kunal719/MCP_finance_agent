
import sys
import unittest
from pathlib import Path

from mcp_hub.client.connection import ConnectionManager


PROJECT_ROOT = Path(__file__).resolve().parents[1]


class TestConnectionManager(unittest.IsolatedAsyncioTestCase):

    async def asyncSetUp(self):
        self.manager = ConnectionManager()

    async def asyncTearDown(self):
        await self.manager.disconnect_all()

    async def test_local_stdio_connection(self):

        await self.manager.connect_stdio(
            name="budget",
            command=sys.executable,
            args=[
                "-m",
                "mcp_hub.servers.budget_server.main",
            ],
            cwd=str(PROJECT_ROOT),
        )

        # Check connection status
        self.assertTrue(
            self.manager.is_connected("budget")
        )

        # Retrieve active client
        client = self.manager.get_client("budget")
        self.assertIsNotNone(client)

        # Discover tools
        tools = await client.list_tools()

        tool_names = {tool.name for tool in tools}

        expected_tools = {
            "create_budget",
            "get_budgets",
            "update_budget",
            "delete_budget",
            "analyze_budgets",
        }

        self.assertTrue(expected_tools.issubset(tool_names))

        # Discover resources
        resources = await client.list_resources()

        resource_uris = {
            str(resource.uri) for resource in resources
        }

        self.assertIn("budget://guidelines", resource_uris)

        # Discover prompts
        prompts = await client.list_prompts()

        prompt_names = {
            prompt.name for prompt in prompts
        }

        self.assertIn("monthly_budget_review", prompt_names)

        # Check connection metadata
        connections = self.manager.list_connections()

        self.assertEqual(len(connections), 1)
        self.assertEqual(connections[0]["name"], "budget")
        self.assertEqual(connections[0]["transport"], "stdio")

        # Disconnect
        await self.manager.disconnect("budget")

        self.assertFalse(
            self.manager.is_connected("budget")
        )


if __name__ == "__main__":
    unittest.main()