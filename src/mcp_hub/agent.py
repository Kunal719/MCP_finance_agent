import os

from dotenv import load_dotenv
from psycopg_pool import AsyncConnectionPool
from langgraph.checkpoint.postgres.aio import AsyncPostgresSaver

from mcp_hub.client.manager import MCPHubManager
from mcp_hub.orchestration.budget_orchestrator import initialize_llm, build_mcp_tools, build_budget_graph

from langgraph.errors import GraphRecursionError


class FinanceAgent:
    """Initialize and manage the MCP-powered finance agent"""

    def __init__(self):
        self.manager = MCPHubManager()
        self.graph = None
        self.db_pool = None
        self.checkpointer = None

    async def initialize(self):
        """Connect MCP servers and initialize LangGraph agent"""

        await self.manager.connect_all()

        tools = await build_mcp_tools(
            self.manager.discovery_manager,
            self.manager.executor
        )

        load_dotenv()

        postgres_uri = os.getenv("POSTGRES_URI")

        if not postgres_uri:
            raise RuntimeError("POSTGRES_URI is missing")

        self.db_pool = AsyncConnectionPool(
            conninfo=postgres_uri,
            max_size=5,
            kwargs={"autocommit": True},
            open=False
        )
        await self.db_pool.open()

        self.checkpointer = AsyncPostgresSaver(self.db_pool)
        await self.checkpointer.setup()

        llm = initialize_llm()

        self.graph = build_budget_graph(llm, tools, checkpointer=self.checkpointer)

    async def run(self, user_input: str, thread_id: str) -> str:
        """Execute the agent for a user request"""

        if self.graph is None:
            raise RuntimeError("FinanceAgent is not initialized")

        try:
            result = await self.graph.ainvoke(
                {
                "messages":[
                    {
                        "role":"user",
                        "content": user_input
                    }
                ],
                "final_response": "",
                "error": ""
                },
                config={
                    "recursion_limit": 15,
                    "configurable":{
                        "thread_id": thread_id
                    }
                },
            )

            return result["final_response"]

        except GraphRecursionError:
            return (
            "I couldn't complete your request because the agent reached its execution limit. "
            "Please try simplifying your request."
            )

    async def shutdown(self):

        await self.manager.shutdown()

        if self.db_pool:
            await self.db_pool.close()