
import asyncio

from fastmcp import Client


URL = "https://successful-lime-worm.fastmcp.app/mcp/"


async def main():
    print("Starting OAuth authentication...")

    async with Client(URL) as client:

        tools = await client.list_tools()

        print("\nDiscovered Expense Tracker tools:")
        for tool in tools:
            print(f"- {tool.name}")

        resources = await client.list_resources()
        print("\nResources:")
        for resource in resources:
            print(f"- {resource.uri}")


if __name__ == "__main__":
    asyncio.run(main())
