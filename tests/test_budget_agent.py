
import unittest
import asyncio
import time

from langchain_core.messages import AIMessage, HumanMessage
from langchain_core.tools import StructuredTool

from mcp_hub.orchestration.budget_orchestrator import (
    build_budget_graph,
)

from langchain_core.messages import (
    AIMessage,
    HumanMessage,
    ToolMessage,
)

from mcp_hub.orchestration.budget_orchestrator import (
    build_budget_graph,
    MCPToolExecutionError,
)

from langgraph.errors import GraphRecursionError


class FakeLLM:
    """Mock LLM that returns predefined responses."""

    def __init__(self, responses):
        self.responses = list(responses)
        self.received_messages = []

    def bind_tools(self, tools):
        """Simulate binding tools to the LLM."""
        self.bound_tools = tools
        return self

    async def ainvoke(self, messages):
        """Return the next predefined LLM response."""
        self.received_messages.append(messages)

        if not self.responses:
            raise RuntimeError("No more mock LLM responses available.")

        return self.responses.pop(0)


class TestBudgetAgent(unittest.IsolatedAsyncioTestCase):

    async def test_agent_returns_final_response(self):
        """Test that the agent returns a response without calling tools."""

        fake_llm = FakeLLM([
            AIMessage(content="I can help manage your monthly budgets.")
        ])

        graph = build_budget_graph(fake_llm, [])

        result = await graph.ainvoke({
            "messages": [
                HumanMessage(content="What can you help me with?")
            ],
            "final_response": "",
            "error": "",
        })

        self.assertEqual(
            result["final_response"],
            "I can help manage your monthly budgets.",
        )

        self.assertEqual(len(fake_llm.received_messages), 1)

    async def test_agent_executes_tool_and_returns_response(self):
        """Test the agent-to-tool-to-agent execution cycle."""

        tool_called = False

        async def mock_lookup(month: str):
            nonlocal tool_called
            tool_called = True
            return f"Budget information for {month}"

        mock_tool = StructuredTool.from_function(
            coroutine=mock_lookup,
            name="budget__get_budgets",
            description="Retrieve monthly budgets.",
        )

        fake_llm = FakeLLM([
            AIMessage(
                content="",
                tool_calls=[
                    {
                        "name": "budget__get_budgets",
                        "args": {"month": "2026-11"},
                        "id": "call_1",
                        "type": "tool_call",
                    }
                ],
            ),
            AIMessage(
                content="Your November budget information has been retrieved."
            ),
        ])

        graph = build_budget_graph(fake_llm, [mock_tool])

        result = await graph.ainvoke({
            "messages": [
                HumanMessage(
                    content="Retrieve my November 2026 budgets."
                )
            ],
            "final_response": "",
            "error": "",
        })

        self.assertTrue(tool_called)

        self.assertEqual(
            result["final_response"],
            "Your November budget information has been retrieved.",
        )

        # First LLM call requests a tool.
        # Second LLM call receives the tool result.
        self.assertEqual(len(fake_llm.received_messages), 2)

    async def test_parallel_tool_execution(self):
        """Verify independent tools execute concurrently."""

        async def expense_lookup():
            await asyncio.sleep(1)
            return "Expense data retrieved"

        async def budget_lookup():
            await asyncio.sleep(1)
            return "Budget data retrieved"

        tools = [
            StructuredTool.from_function(
                coroutine=expense_lookup,
                name="expense_lookup",
                description="Retrieve expense information.",
            ),
            StructuredTool.from_function(
                coroutine=budget_lookup,
                name="budget_lookup",
                description="Retrieve budget information.",
            ),
        ]

        fake_llm = FakeLLM([
            AIMessage(
                content="",
                tool_calls=[
                    {
                        "name": "expense_lookup",
                        "args": {},
                        "id": "call_1",
                        "type": "tool_call",
                    },
                    {
                        "name": "budget_lookup",
                        "args": {},
                        "id": "call_2",
                        "type": "tool_call",
                    },
                ],
            ),
            AIMessage(content="Both datasets were retrieved successfully."),
        ])

        graph = build_budget_graph(fake_llm, tools)

        start = time.perf_counter()

        result = await graph.ainvoke({
            "messages": [
                HumanMessage(content="Retrieve my expenses and budgets.")
            ],
            "final_response": "",
            "error": "",
        })

        elapsed = time.perf_counter() - start

        self.assertEqual(
            result["final_response"],
            "Both datasets were retrieved successfully.",
        )

        self.assertLess(elapsed, 1.8)

    async def test_tool_error_is_returned_to_agent(self):
        """Verify ToolNode catches tool errors and returns them to the agent."""

        async def failing_tool():
            
            raise MCPToolExecutionError(
                "Amount must be positive"
            )

        mock_tool = StructuredTool.from_function(
            coroutine=failing_tool,
            name="expense__add_expense",
            description="Add an expense.",
        )

        fake_llm = FakeLLM([
            # First response: LLM requests the tool.
            AIMessage(
                content="",
                tool_calls=[
                    {
                        "name": "expense__add_expense",
                        "args": {},
                        "id": "call_error_1",
                        "type": "tool_call",
                    }
                ],
            ),

            # Second response: LLM receives the error and responds.
            AIMessage(
                content="The expense amount must be positive."
            ),
        ])

        graph = build_budget_graph(fake_llm, [mock_tool])

        result = await graph.ainvoke({
            "messages": [
                HumanMessage(content="Add an expense.")
            ],
            "final_response": "",
            "error": "",
        })

        # Verify the final response.
        self.assertEqual(
            result["final_response"],
            "The expense amount must be positive.",
        )

        # Verify that the LLM was invoked twice.
        self.assertEqual(len(fake_llm.received_messages), 2)

        # Inspect the messages received during the second LLM invocation.
        second_llm_messages = fake_llm.received_messages[1]

        tool_messages = [
            message
            for message in second_llm_messages
            if isinstance(message, ToolMessage)
        ]

        self.assertEqual(len(tool_messages), 1)

        self.assertIn(
            "Amount must be positive",
            tool_messages[0].content,
        )

        self.assertEqual(
            tool_messages[0].tool_call_id,
            "call_error_1",
        )

    async def test_graph_stops_at_recursion_limit(self):
        """Verify graph execution stops when recursion limit is reached."""

        async def mock_tool():
            return "Tool executed"

        mock_tool_instance = StructuredTool.from_function(
            coroutine=mock_tool,
            name="budget_lookup",
            description="Retrieve budget information.",
        )

        # Keep requesting the same tool.
        responses = [
            AIMessage(
                content="",
                tool_calls=[
                    {
                        "name": "budget_lookup",
                        "args": {},
                        "id": f"call_{i}",
                        "type": "tool_call",
                    }
                ],
            )
            for i in range(10)
        ]

        fake_llm = FakeLLM(responses)

        graph = build_budget_graph(fake_llm, [mock_tool_instance])

        with self.assertRaises(GraphRecursionError):
            await graph.ainvoke(
                {
                    "messages": [
                        HumanMessage(content="Retrieve my budget.")
                    ],
                    "final_response": "",
                    "error": "",
                },
                config={"recursion_limit": 5},
            )


if __name__ == "__main__":
    unittest.main()