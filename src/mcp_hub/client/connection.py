
from contextlib import AsyncExitStack
from dataclasses import dataclass
from typing import Any

from fastmcp import Client
from fastmcp.client.transports import (
    StdioTransport,
    StreamableHttpTransport,
)


@dataclass
class ServerConnection:
    """Represents an active MCP server connection."""

    name: str
    client: Client
    transport: str
    exit_stack: AsyncExitStack


class ConnectionManager:
    """Manage connections to multiple MCP servers."""

    def __init__(self):
        self._connections: dict[str, ServerConnection] = {}

    async def _establish_connection(
        self,
        name: str,
        transport: Any,
        transport_name: str,
    ) -> None:
        """Create and maintain an active MCP session."""

        exit_stack = AsyncExitStack()

        try:
            client = Client(transport)

            await exit_stack.enter_async_context(client)

            self._connections[name] = ServerConnection(
                name=name,
                client=client,
                transport=transport_name,
                exit_stack=exit_stack,
            )

        except Exception:
            await exit_stack.aclose()
            raise
    

    async def connect_stdio(
        self,
        name: str,
        command: str,
        args: list[str],
        cwd: str | None = None,
        env: dict[str, str] | None = None,
    ) -> None:
        """Connect to a local MCP server using STDIO."""

        if name in self._connections:
            raise ValueError(f"Server '{name}' is already connected.")

        transport = StdioTransport(
            command=command,
            args=args,
            cwd=cwd,
            env=env,
            keep_alive=False
        )

        await self._establish_connection(
            name=name,
            transport=transport,
            transport_name="stdio",
        )

    async def connect_http(
        self,
        name: str,
        url: str,
        headers: dict[str, str] | None = None,
    ) -> None:
        """Connect to a remote MCP server using Streamable HTTP."""

        if name in self._connections:
            raise ValueError(f"Server '{name}' is already connected.")

        transport = StreamableHttpTransport(
            url=url,
            headers=headers,
        )

        await self._establish_connection(
            name=name,
            transport=transport,
            transport_name="streamable-http",
        )

    def get_client(self, name: str) -> Client:
        """Retrieve an active client by server name."""

        connection = self._connections.get(name)

        if connection is None:
            raise ValueError(
                f"Server '{name}' is not connected."
            )

        return connection.client

    def is_connected(self, name: str) -> bool:
        """Check whether a server has an active managed session."""

        return name in self._connections

    def list_connections(self) -> list[dict]:
        """Return information about currently managed connections."""

        return [
            {
                "name": connection.name,
                "transport": connection.transport,
                "status": "connected",
            }
            for connection in self._connections.values()
        ]

    async def disconnect(self, name: str) -> None:
        """Close an individual server connection."""

        connection = self._connections.pop(name, None)

        if connection is None:
            return

        await connection.exit_stack.aclose()

    async def disconnect_all(self) -> None:
        """Close all active server connections."""

        connections = list(self._connections.values())
        self._connections.clear()

        for connection in connections:
            await connection.exit_stack.aclose()