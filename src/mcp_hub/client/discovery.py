
from typing import Any

from .connection import ConnectionManager


class DiscoveryManager:
    """Discover MCP capabilities across connected servers."""

    def __init__(self, connection_manager: ConnectionManager):
        self.connection_manager = connection_manager

    @staticmethod
    def _serialize(items: list[Any]) -> list[dict]:
        """Convert MCP objects into dictionaries."""

        return [
            item.model_dump(mode="json")
            for item in items
        ]

    async def discover_tools(self, server_name: str) -> list[dict]:
        """Discover tools exposed by a specific server."""

        client = self.connection_manager.get_client(server_name)
        tools = await client.list_tools()

        return self._serialize(tools)

    async def discover_resources(self, server_name: str) -> list[dict]:
        """Discover resources exposed by a specific server."""

        client = self.connection_manager.get_client(server_name)
        resources = await client.list_resources()

        return self._serialize(resources)

    async def discover_prompts(self, server_name: str) -> list[dict]:
        """Discover prompts exposed by a specific server."""

        client = self.connection_manager.get_client(server_name)
        prompts = await client.list_prompts()

        return self._serialize(prompts)

    async def discover_all(self, server_name: str) -> dict:
        """Discover all supported capabilities of a server."""

        return {
            "server": server_name,
            "tools": await self.discover_tools(server_name),
            "resources": await self.discover_resources(server_name),
            "prompts": await self.discover_prompts(server_name),
        }

    async def discover_all_servers(self) -> dict:
        """Discover capabilities across all connected servers."""

        results = {}

        for connection in self.connection_manager.list_connections():
            server_name = connection["name"]

            results[server_name] = await self.discover_all(
                server_name
            )

        return results