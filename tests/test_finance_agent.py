import unittest
from unittest.mock import Mock, AsyncMock

from langgraph.errors import GraphRecursionError
from mcp_hub.agent import FinanceAgent


class TestFinanceAgent(unittest.IsolatedAsyncioTestCase):

    async def test_recursion_limit_returns_friendly_message(self):
        agent = FinanceAgent()

        agent.graph = Mock()
        agent.graph.ainvoke = AsyncMock(
            side_effect=GraphRecursionError(
                "Recursion limit reached"
            )
        )

        result = await agent.run("Analyze my expenses")

        self.assertIn(
            "reached its execution limit",
            result,
        )

        agent.graph.ainvoke.assert_awaited_once()


if __name__ == "__main__":
    unittest.main()