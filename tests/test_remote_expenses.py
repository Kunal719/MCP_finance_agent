import asyncio
from mcp_hub.client.manager import MCPHubManager


async def main():
    manager = MCPHubManager()

    try:
        await manager.connect_all()

        result = await manager.executor.execute_tool(
            server_name="expense",
            tool_name="list_expenses",
            arguments={
                "start_date": "2020-01-01",
                "end_date": "2030-12-31",
            },
        )

        print(result)

        print("\nExpense tool result:")
        print(result)

    finally:
        await manager.shutdown()


if __name__ == "__main__":
    asyncio.run(main())