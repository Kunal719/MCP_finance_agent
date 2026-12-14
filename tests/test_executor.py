
import sys
import unittest
import tempfile
from pathlib import Path

from mcp_hub.client.connection import ConnectionManager
from mcp_hub.client.executor import MCPExecutor

from types import SimpleNamespace
from unittest.mock import AsyncMock, MagicMock


PROJECT_ROOT = Path(__file__).resolve().parents[1]


class TestMCPExecutor(unittest.IsolatedAsyncioTestCase):

    async def asyncSetUp(self):
        self.temp_dir = tempfile.TemporaryDirectory()

        self.manager = ConnectionManager()
        self.executor = MCPExecutor(self.manager)

        await self.manager.connect_stdio(
            name="budget",
            command=sys.executable,
            args=[
                "-m",
                "mcp_hub.servers.budget_server.main",
            ],
            cwd=str(PROJECT_ROOT),
            env={
                "MCP_HUB_DATA_DIR": self.temp_dir.name,
            },
        )

    async def asyncTearDown(self):
        await self.manager.disconnect_all()
        self.temp_dir.cleanup()

    async def test_execute_tool(self):
        result = await self.executor.execute_tool(
            server_name="budget",
            tool_name="create_budget",
            arguments={
                "month": "2026-12",
                "category": "Test Category",
                "amount": 5000,
            },
        )

        self.assertIsInstance(result, dict)
        self.assertFalse(result.get("isError", False))

    async def test_read_resource(self):
        result = await self.executor.read_resource(
            server_name="budget",
            resource_uri="budget://guidelines",
        )

        self.assertEqual(
            result["uri"],
            "budget://guidelines",
        )

        self.assertTrue(result["contents"])

    async def test_get_prompt(self):
        result = await self.executor.get_prompt(
            server_name="budget",
            prompt_name="monthly_budget_review",
            arguments={"month": "2026-12"},
        )

        self.assertTrue(result["messages"])

    async def test_unknown_server(self):
        with self.assertRaises(ValueError):
            await self.executor.execute_tool(
                server_name="unknown",
                tool_name="some_tool",
            )



class TestMCPExecutorErrorHandling(unittest.IsolatedAsyncioTestCase):

    async def asyncSetUp(self):
        self.manager = MagicMock()
        self.executor = MCPExecutor(self.manager)

        self.client = MagicMock()
        self.client.call_tool = AsyncMock()

        self.manager.get_client.return_value = self.client

    async def test_tool_execution_success(self):
        """Verify successful MCP tool execution."""

        self.client.call_tool.return_value = SimpleNamespace(
            content=[],
            structured_content={"status": "success"},
            is_error=False,
        )

        result = await self.executor.execute_tool(
            server_name="budget",
            tool_name="get_budgets",
            arguments={"month": "2026-12"},
        )

        self.assertFalse(result["isError"])
        self.assertEqual(
            result["structured_content"]["status"],
            "success",
        )

        self.client.call_tool.assert_awaited_once_with(
            "get_budgets",
            {"month": "2026-12"},
        )

    async def test_mcp_tool_returns_error(self):
        """Verify MCP protocol-level tool errors are preserved."""

        self.client.call_tool.return_value = SimpleNamespace(
            content=[],
            structured_content=None,
            is_error=True,
        )

        result = await self.executor.execute_tool(
            server_name="budget",
            tool_name="get_budgets",
        )

        self.assertTrue(result["isError"])

    async def test_tool_execution_exception(self):
        """Verify execution exceptions propagate to the caller."""

        self.client.call_tool.side_effect = RuntimeError(
            "MCP server connection failed"
        )

        with self.assertRaisesRegex(
            RuntimeError,
            "MCP server connection failed",
        ):
            await self.executor.execute_tool(
                server_name="budget",
                tool_name="get_budgets",
            )


if __name__ == "__main__":
    unittest.main()
