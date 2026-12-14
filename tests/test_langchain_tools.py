
import asyncio

from mcp_hub.client.manager import MCPHubManager
from mcp_hub.orchestration.budget_orchestrator import build_mcp_tools


async def main():
    manager = MCPHubManager()

    try:
        await manager.connect_all()

        tools = await build_mcp_tools(
            manager.discovery_manager,
            manager.executor,
        )

        print(f"\nTotal LangChain tools discovered: {len(tools)}")

        for tool in tools:
            print(f"\nTool: {tool.name}")
            print(f"Description: {tool.description}")
            print(f"Schema: {tool.args_schema}")

    finally:
        await manager.shutdown()


if __name__ == "__main__":
    asyncio.run(main())
