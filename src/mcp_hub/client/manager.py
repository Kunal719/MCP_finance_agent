
from pathlib import Path
from typing import Any

import yaml

from mcp_hub.client.connection import ConnectionManager
from mcp_hub.client.discovery import DiscoveryManager
from mcp_hub.client.executor import MCPExecutor


PROJECT_ROOT = Path(__file__).resolve().parents[3]


class MCPHubManager:
    """Central manager for configuring and managing MCP servers."""

    def __init__(self, config_path: str | Path | None = None):
        self.config_path = (
            Path(config_path)
            if config_path
            else PROJECT_ROOT / "config" / "servers.yaml"
        )

        if not self.config_path.is_absolute():
            self.config_path = PROJECT_ROOT / self.config_path

        self.connection_manager = ConnectionManager()
        self.discovery_manager = DiscoveryManager(
            self.connection_manager
        )
        self.executor = MCPExecutor(self.connection_manager)

    def load_config(self) -> dict[str, Any]:
        """Load MCP server configurations from YAML."""

        if not self.config_path.exists():
            raise FileNotFoundError(
                f"Configuration file not found: {self.config_path}"
            )

        with self.config_path.open("r", encoding="utf-8") as file:
            config = yaml.safe_load(file) or {}

        servers = config.get("servers")

        if not isinstance(servers, dict) or not servers:
            raise ValueError(
                "Configuration must contain at least one server."
            )

        return servers

    async def connect_server(
        self,
        name: str,
        config: dict[str, Any],
    ) -> None:
        """Connect to one server using its configured transport."""

        transport = config.get("transport")

        if transport == "stdio":
            cwd = config.get("cwd", ".")

            if cwd is not None:
                cwd = Path(cwd)
                if not cwd.is_absolute():
                    cwd = PROJECT_ROOT / cwd

            await self.connection_manager.connect_stdio(
                name=name,
                command=config["command"],
                args=config.get("args", []),
                cwd=str(cwd) if cwd else None,
                env=config.get("env"),
            )

        elif transport == "streamable-http":
            await self.connection_manager.connect_http(
                name=name,
                url=config["url"],
                headers=config.get("headers"),
            )

        else:
            raise ValueError(
                f"Unsupported transport '{transport}' for server '{name}'."
            )

    async def connect_all(self) -> dict[str, Any]:
        """Connect to all configured servers and discover capabilities."""

        servers = self.load_config()
        discovery_results = {}

        try:
            for name, config in servers.items():
                await self.connect_server(name, config)

                discovery_results[name] = (
                    await self.discovery_manager.discover_all(name)
                )

            return discovery_results

        except Exception:
            await self.connection_manager.disconnect_all()
            raise

    async def shutdown(self) -> None:
        """Disconnect all active MCP servers."""

        await self.connection_manager.disconnect_all()

    def get_connections(self) -> list[dict]:
        """Return the currently active connections."""

        return self.connection_manager.list_connections()