
import sys
import unittest
from pathlib import Path

from mcp_hub.client.connection import ConnectionManager
from mcp_hub.client.discovery import DiscoveryManager


PROJECT_ROOT = Path(__file__).resolve().parents[1]


class TestDiscoveryManager(unittest.IsolatedAsyncioTestCase):

    async def asyncSetUp(self):
        self.connection_manager = ConnectionManager()
        self.discovery = DiscoveryManager(
            self.connection_manager
        )

        await self.connection_manager.connect_stdio(
            name="budget",
            command=sys.executable,
            args=[
                "-m",
                "mcp_hub.servers.budget_server.main",
            ],
            cwd=str(PROJECT_ROOT),
        )

    async def asyncTearDown(self):
        await self.connection_manager.disconnect_all()

    async def test_discover_tools(self):
        tools = await self.discovery.discover_tools("budget")

        names = {tool["name"] for tool in tools}

        expected = {
            "create_budget",
            "get_budgets",
            "update_budget",
            "delete_budget",
            "analyze_budgets",
        }

        self.assertTrue(expected.issubset(names))

    async def test_discover_resources(self):
        resources = await self.discovery.discover_resources(
            "budget"
        )

        uris = {resource["uri"] for resource in resources}

        self.assertIn("budget://guidelines", uris)

    async def test_discover_prompts(self):
        prompts = await self.discovery.discover_prompts(
            "budget"
        )

        names = {prompt["name"] for prompt in prompts}

        self.assertIn("monthly_budget_review", names)

    async def test_discover_all(self):
        result = await self.discovery.discover_all("budget")

        self.assertEqual(result["server"], "budget")
        self.assertEqual(len(result["tools"]), 5)
        self.assertEqual(len(result["resources"]), 1)
        self.assertEqual(len(result["prompts"]), 1)

    async def test_discover_all_servers(self):
        result = await self.discovery.discover_all_servers()

        self.assertIn("budget", result)


if __name__ == "__main__":
    unittest.main()
