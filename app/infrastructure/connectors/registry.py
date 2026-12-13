"""
Connector Registry - Central registry for all DataConnector implementations.
"""
from typing import Optional, Union
from datetime import date

from app.infrastructure.connectors.base import DataConnector, ConnectorInfo
from app.infrastructure.connectors.nyc_socrata import NYCSocrataConnector
from app.infrastructure.connectors.egypt_mock import EgyptMockConnector


class ConnectorRegistry:
    """Registry for data connectors. Add new connectors here."""

    def __init__(self):
        self._connectors: dict[str, DataConnector] = {}
        self._register_defaults()

    def _register_defaults(self):
        """Register built-in connectors."""
        self.register(NYCSocrataConnector())
        self.register(EgyptMockConnector())

    def register(self, connector: DataConnector):
        """Register a connector."""
        self._connectors[connector.name] = connector

    def get(self, name: str) -> Union[DataConnector, None]:
        """Get a connector by name."""
        return self._connectors.get(name)

    def get_all(self) -> list[DataConnector]:
        """Get all registered connectors."""
        return list(self._connectors.values())

    def get_active(self) -> list[DataConnector]:
        """Get all active connectors."""
        return [c for c in self._connectors.values() if c.health_check().__await__().__await__().is_active]

    async def health_check_all(self) -> list[ConnectorInfo]:
        """Get health status for all connectors."""
        results = []
        for connector in self._connectors.values():
            try:
                info = await connector.health_check()
                results.append(info)
            except Exception as e:
                results.append(ConnectorInfo(
                    name=connector.name,
                    display_name=connector.display_name,
                    description=connector.description,
                    is_active=False,
                    last_error=str(e)
                ))
        return results


# Global registry instance
registry = ConnectorRegistry()


def get_registry() -> ConnectorRegistry:
    """Get the global connector registry."""
    return registry

