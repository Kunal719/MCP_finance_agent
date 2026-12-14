import json
import unittest
from unittest.mock import AsyncMock, Mock, patch

from mcp_hub.orchestration.budget_orchestrator import (
    build_mcp_tools,
    MCPToolExecutionError,
)


class TestMCPToolAdapter(unittest.IsolatedAsyncioTestCase):

    async def asyncSetUp(self):
        self.discovery_manager = Mock()

        self.discovery_manager.discover_all_servers = AsyncMock(
            return_value={
                "expense": {
                    "tools": [
                        {
                            "name": "add_expense",
                            "description": "Add an expense",
                            "input_schema": {
                                "type": "object",
                                "properties": {},
                            },
                        }
                    ]
                }
            }
        )

        self.executor = Mock()
        self.executor.execute_tool = AsyncMock()

        self.tools = await build_mcp_tools(
            self.discovery_manager,
            self.executor,
        )

        self.tool = self.tools[0]

    async def test_successful_execution(self):
        self.executor.execute_tool.return_value = {
            "content": [
                {"type": "text", "text": "Expense added"}
            ],
            "structured_content": {
                "status": "success"
            },
            "isError": False,
        }

        result = await self.tool.ainvoke({})

        parsed_result = json.loads(result)

        self.assertFalse(parsed_result["isError"])
        self.assertEqual(
            parsed_result["structured_content"]["status"],
            "success",
        )

        self.executor.execute_tool.assert_awaited_once_with(
            server_name="expense",
            tool_name="add_expense",
            arguments={},
        )

    async def test_mcp_protocol_error(self):
        self.executor.execute_tool.return_value = {
            "content": [
                {"type": "text", "text": "Invalid amount"}
            ],
            "structured_content": None,
            "isError": True,
        }

        with self.assertRaises(MCPToolExecutionError):
            await self.tool.ainvoke({})

    async def test_application_level_error(self):
        self.executor.execute_tool.return_value = {
            "content": [
                {"type": "text", "text": "Invalid amount"}
            ],
            "structured_content": {
                "status": "error",
                "message": "Amount must be positive",
            },
            "isError": False,
        }

        with self.assertRaises(MCPToolExecutionError):
            await self.tool.ainvoke({})

    async def test_unexpected_exception_propagates(self):
        self.executor.execute_tool.side_effect = TimeoutError(
            "MCP server connection timed out"
        )

        with self.assertRaises(TimeoutError):
            await self.tool.ainvoke({})

    async def test_read_tool_retries_after_timeout(self):
        self.executor.execute_tool.side_effect = [
            TimeoutError("Temporary timeout"),
            {
                "content": [{"type": "text", "text": "Budgets retrieved"}],
                "structured_content": {"status": "success"},
                "isError": False,
            },
        ]

        read_tool = Mock()
        read_tool.name = "get_budgets"

        with patch(
            "mcp_hub.orchestration.budget_orchestrator.asyncio.sleep",
            new_callable=AsyncMock,
        ):
            # Use a separately discovered read tool.
            self.discovery_manager.discover_all_servers.return_value = {
                "budget": {
                    "tools": [{
                        "name": "get_budgets",
                        "description": "Retrieve budgets",
                        "input_schema": {
                            "type": "object",
                            "properties": {},
                        },
                    }]
                }
            }

            tools = await build_mcp_tools(
                self.discovery_manager,
                self.executor,
            )

            result = await tools[0].ainvoke({})

        self.assertEqual(self.executor.execute_tool.await_count, 2)
        self.assertIn("Budgets retrieved", result)

    async def test_write_tool_does_not_retry(self):
        self.executor.execute_tool.side_effect = TimeoutError(
            "Connection timed out"
        )

        with self.assertRaises(TimeoutError):
            await self.tool.ainvoke({})

        self.executor.execute_tool.assert_awaited_once()

if __name__ == "__main__":
    unittest.main()