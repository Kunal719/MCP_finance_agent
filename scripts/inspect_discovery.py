
import asyncio

from mcp_hub.client.manager import MCPHubManager


async def main():
    manager = MCPHubManager()

    try:
        await manager.connect_all()

        discovered = (
            await manager.discovery_manager.discover_all_servers()
        )

        for server_name, server_data in discovered.items():
            print(f"\nSERVER: {server_name}")

            for tool in server_data["tools"]:
                print(tool)
                break

    finally:
        await manager.shutdown()


if __name__ == "__main__":
    asyncio.run(main())