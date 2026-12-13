"""Connector registry and plugin model tests."""
import pytest
from unittest.mock import AsyncMock, MagicMock
from datetime import date

from app.infrastructure.connectors.base import DataConnector, ConnectorInfo
from app.infrastructure.connectors.registry import get_registry, ConnectorRegistry
from app.infrastructure.connectors.nyc_socrata import NYCSocrataConnector
from app.infrastructure.connectors.egypt_mock import EgyptMockConnector
from app.domain.value_objects import Location
from app.domain.entities import Competitor, AreaStats


class TestConnectorRegistry:
    """Test connector registry and plugin model."""

    def test_registry_has_default_connectors(self):
        registry = ConnectorRegistry()
        assert "nyc_socrata" in registry._connectors
        assert "egypt_mock" in registry._connectors

    def test_get_connector(self):
        registry = ConnectorRegistry()
        nyc = registry.get("nyc_socrata")
        egypt = registry.get("egypt_mock")
        assert nyc is not None
        assert egypt is not None
        assert registry.get("nonexistent") is None

    def test_get_all_connectors(self):
        registry = ConnectorRegistry()
        all_connectors = registry.get_all()
        assert len(all_connectors) == 2
        names = {c.name for c in all_connectors}
        assert names == {"nyc_socrata", "egypt_mock"}

    @pytest.mark.asyncio
    async def test_health_check_all(self):
        registry = ConnectorRegistry()
        results = await registry.health_check_all()
        assert len(results) == 2
        for r in results:
            assert isinstance(r, ConnectorInfo)
            assert r.name in ["nyc_socrata", "egypt_mock"]


class TestEgyptMockConnector:
    """Test Egypt mock connector - proves plugin model works."""

    @pytest.fixture
    def connector(self):
        return EgyptMockConnector()

    @pytest.mark.asyncio
    async def test_fetch_by_zip(self, connector):
        location = Location(type='zip', value='11511')
        results = await connector.fetch(location)
        assert len(results) > 0
        for c in results:
            assert c.zipcode == '11511'

    @pytest.mark.asyncio
    async def test_fetch_by_borough(self, connector):
        location = Location(type='borough', value='Cairo')
        results = await connector.fetch(location)
        assert len(results) > 0
        for c in results:
            assert c.borough == 'Cairo'

    @pytest.mark.asyncio
    async def test_fetch_by_point(self, connector):
        location = Location(type='point', value='30.05,31.23', radius_meters=5000)
        results = await connector.fetch(location)
        # Should find nearby restaurants
        assert isinstance(results, list)

    @pytest.mark.asyncio
    async def test_fetch_by_cuisine(self, connector):
        location = Location(type='borough', value='Cairo')
        results = await connector.fetch(location, cuisine='Egyptian')
        for c in results:
            assert 'Egyptian' in c.cuisine

    @pytest.mark.asyncio
    async def test_stats_for_zip(self, connector):
        location = Location(type='zip', value='11511')
        stats = await connector.stats(location)
        assert stats is not None
        assert stats.zipcode == '11511'
        assert stats.median_income > 0
        assert stats.population > 0

    @pytest.mark.asyncio
    async def test_health_check(self, connector):
        info = await connector.health_check()
        assert info.name == "egypt_mock"
        assert info.is_active is True

    @pytest.mark.asyncio
    async def test_sync(self, connector):
        count = await connector.sync()
        assert count == 10  # 10 mock restaurants


class TestNYCSocrataConnector:
    """Test NYC Socrata connector structure (without live API)."""

    def test_connector_properties(self):
        connector = NYCSocrataConnector()
        assert connector.name == "nyc_socrata"
        assert "NYC" in connector.display_name
        assert "Socrata" in connector.display_name

    @pytest.mark.asyncio
    async def test_health_check_no_token(self):
        connector = NYCSocrataConnector(app_token=None)
        info = await connector.health_check()
        assert info.is_active is False
        assert "token" in info.last_error.lower()


class TestPluginModel:
    """Test that plugin model works - new connector = no core changes."""

    def test_both_connectors_implement_protocol(self):
        """Both connectors should satisfy DataConnector protocol."""
        nyc = NYCSocrataConnector()
        egypt = EgyptMockConnector()

        # Check required methods exist
        assert hasattr(nyc, 'fetch')
        assert hasattr(nyc, 'stats')
        assert hasattr(nyc, 'health_check')
        assert hasattr(nyc, 'sync')
        assert hasattr(egypt, 'fetch')
        assert hasattr(egypt, 'stats')
        assert hasattr(egypt, 'health_check')
        assert hasattr(egypt, 'sync')

    @pytest.mark.asyncio
    async def test_same_interface_different_implementations(self):
        """Both connectors work through same interface."""
        registry = ConnectorRegistry()
        connectors = registry.get_all()

        for connector in connectors:
            # Should be able to call health_check on any connector
            info = await connector.health_check()
            assert isinstance(info, ConnectorInfo)
            assert info.name == connector.name


if __name__ == "__main__":
    pytest.main([__file__, "-v"])