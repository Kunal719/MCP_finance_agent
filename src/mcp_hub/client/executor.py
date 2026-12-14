
from typing import Any

from .connection import ConnectionManager


class MCPExecutor:
    """Execute tools and access resources and prompts across MCP servers."""

    def __init__(self, connection_manager: ConnectionManager):
        self.connection_manager = connection_manager

    
    @staticmethod
    def _serialize_tool_result(result) -> dict:
        """Normalize an MCP CallToolResult into a dictionary."""

        content = []

        for item in result.content:
            if hasattr(item, "text"):
                content.append({
                    "type": "text",
                    "text": item.text,
                })
            else:
                content.append({
                    "type": getattr(item, "type", "unknown"),
                    "data": str(item),
                })

        structured_content = getattr(
            result, "structured_content", None
        )

        is_error = getattr(
            result, "is_error",
            getattr(result, "isError", False)
        )

        return {
            "content": content,
            "structured_content": structured_content,
            "isError": is_error,
        }

    async def execute_tool(
        self,
        server_name: str,
        tool_name: str,
        arguments: dict[str, Any] | None = None,
    ) -> dict:
        """Execute a tool on a specific MCP server."""

        client = self.connection_manager.get_client(server_name)

        result = await client.call_tool(
            tool_name,
            arguments or {},
        )

        return self._serialize_tool_result(result)

    async def read_resource(
        self,
        server_name: str,
        resource_uri: str,
    ) -> dict:
        """Read a resource from a specific MCP server."""

        client = self.connection_manager.get_client(server_name)

        result = await client.read_resource(resource_uri)

        return {
            "server": server_name,
            "uri": resource_uri,
            "contents": [
                content.model_dump(mode="json")
                for content in result
            ],
        }

    async def get_prompt(
        self,
        server_name: str,
        prompt_name: str,
        arguments: dict[str, Any] | None = None,
    ) -> dict:
        """Retrieve a prompt from a specific MCP server."""

        client = self.connection_manager.get_client(server_name)

        result = await client.get_prompt(
            prompt_name,
            arguments or {},
        )

        return result.model_dump(mode="json")