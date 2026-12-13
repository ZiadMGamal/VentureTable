"""API layer tests."""
import pytest
from unittest.mock import AsyncMock, MagicMock, patch
from datetime import date, datetime
from uuid import uuid4

from fastapi.testclient import TestClient
from main import app
from app.infrastructure.repositories.sqlite_repo import SQLiteRepository
from app.domain.entities import User, Venture, Competitor, AreaStats, CostBand
from app.domain.value_objects import Location


@pytest.fixture
def client():
    return TestClient(app)


@pytest.fixture
def mock_repo():
    repo = AsyncMock(spec=SQLiteRepository)
    return repo


class TestAuthEndpoints:
    """Test authentication endpoints."""

    def test_demo_login(self, client):
        response = client.post("/api/v1/auth/demo-login")
        assert response.status_code == 200
        data = response.json()
        assert "access_token" in data
        assert data["token_type"] == "bearer"

    def test_get_me(self, client):
        # First login
        login_resp = client.post("/api/v1/auth/demo-login")
        token = login_resp.json()["access_token"]

        # Then get me
        response = client.get("/api/v1/auth/me", headers={"Authorization": f"Bearer {token}"})
        assert response.status_code == 200
        data = response.json()
        assert data["email"] == "demo@venturetable.app"
        assert data["is_demo"] is True


class TestVentureEndpoints:
    """Test venture CRUD endpoints."""

    def test_create_venture(self, client):
        login_resp = client.post("/api/v1/auth/demo-login")
        token = login_resp.json()["access_token"]

        venture_data = {
            "name": "Test Restaurant",
            "cuisine": "Italian",
            "budget": 250000,
            "target_customers": "Families",
            "seats": 50,
            "preferred_boroughs": ["Manhattan"],
            "location_type": "zip",
            "location_value": "10001",
            "radius_meters": 1000
        }

        response = client.post(
            "/api/v1/ventures",
            json=venture_data,
            headers={"Authorization": f"Bearer {token}"}
        )
        assert response.status_code == 201
        data = response.json()
        assert data["name"] == "Test Restaurant"
        assert data["cuisine"] == "Italian"
        assert "id" in data

    def test_list_ventures(self, client):
        login_resp = client.post("/api/v1/auth/demo-login")
        token = login_resp.json()["access_token"]

        response = client.get("/api/v1/ventures", headers={"Authorization": f"Bearer {token}"})
        assert response.status_code == 200
        data = response.json()
        assert isinstance(data, list)

    def test_get_venture(self, client):
        login_resp = client.post("/api/v1/auth/demo-login")
        token = login_resp.json()["access_token"]

        # Create first
        venture_data = {
            "name": "Test Restaurant",
            "cuisine": "Italian",
            "budget": 250000,
            "target_customers": "Families",
            "seats": 50,
            "preferred_boroughs": ["Manhattan"],
            "location_type": "zip",
            "location_value": "10001"
        }
        create_resp = client.post("/api/v1/ventures", json=venture_data, headers={"Authorization": f"Bearer {token}"})
        venture_id = create_resp.json()["id"]

        # Get
        response = client.get(f"/api/v1/ventures/{venture_id}", headers={"Authorization": f"Bearer {token}"})
        assert response.status_code == 200
        data = response.json()
        assert data["id"] == venture_id


class TestAnalysisEndpoints:
    """Test analysis endpoints."""

    def test_run_analysis(self, client):
        login_resp = client.post("/api/v1/auth/demo-login")
        token = login_resp.json()["access_token"]

        # Create venture
        venture_data = {
            "name": "Test Restaurant",
            "cuisine": "Italian",
            "budget": 250000,
            "target_customers": "Families",
            "seats": 50,
            "preferred_boroughs": ["Manhattan"],
            "location_type": "zip",
            "location_value": "10001"
        }
        create_resp = client.post("/api/v1/ventures", json=venture_data, headers={"Authorization": f"Bearer {token}"})
        venture_id = create_resp.json()["id"]

        # Run analysis
        response = client.post(f"/api/v1/ventures/{venture_id}/analysis", headers={"Authorization": f"Bearer {token}"})
        assert response.status_code == 200
        data = response.json()
        assert data["venture_id"] == venture_id
        assert data["cuisine"] == "Italian"
        assert "competitors" in data
        assert "area_stats" in data

    def test_get_competitors_geojson(self, client):
        response = client.get("/api/v1/competitors?lat=40.75&lon=-73.99&radius=1000&cuisine=Italian")
        assert response.status_code == 200
        data = response.json()
        assert data["type"] == "FeatureCollection"
        assert "features" in data

    def test_get_area_stats(self, client):
        response = client.get("/api/v1/areas/10001/stats")
        assert response.status_code == 200
        data = response.json()
        assert data["zipcode"] == "10001"
        assert "median_income" in data
        assert "population" in data


class TestChatEndpoint:
    """Test chat SSE endpoint."""

    def test_chat_stream(self, client):
        login_resp = client.post("/api/v1/auth/demo-login")
        token = login_resp.json()["access_token"]

        venture_data = {
            "name": "Test Restaurant",
            "cuisine": "Italian",
            "budget": 250000,
            "target_customers": "Families",
            "seats": 50,
            "preferred_boroughs": ["Manhattan"],
            "location_type": "zip",
            "location_value": "10001"
        }
        create_resp = client.post("/api/v1/ventures", json=venture_data, headers={"Authorization": f"Bearer {token}"})
        venture_id = create_resp.json()["id"]

        # Test chat (SSE)
        with client.stream("POST", f"/api/v1/ventures/{venture_id}/chat",
                          json={"message": "How many Italian places?", "language": "en"},
                          headers={"Authorization": f"Bearer {token}"}) as response:
            assert response.status_code == 200
            assert "text/event-stream" in response.headers.get("content-type", "")


class TestPlanEndpoints:
    """Test plan generation endpoints."""

    def test_generate_plan(self, client):
        login_resp = client.post("/api/v1/auth/demo-login")
        token = login_resp.json()["access_token"]

        venture_data = {
            "name": "Test Restaurant",
            "cuisine": "Italian",
            "budget": 250000,
            "target_customers": "Families",
            "seats": 50,
            "preferred_boroughs": ["Manhattan"],
            "location_type": "zip",
            "location_value": "10001"
        }
        create_resp = client.post("/api/v1/ventures", json=venture_data, headers={"Authorization": f"Bearer {token}"})
        venture_id = create_resp.json()["id"]

        # Generate plan
        response = client.post(f"/api/v1/ventures/{venture_id}/plan", json={}, headers={"Authorization": f"Bearer {token}"})
        assert response.status_code == 200
        data = response.json()
        assert "job_id" in data
        assert data["status"] in ["pending", "running"]


class TestAdminEndpoints:
    """Test admin endpoints."""

    def test_get_connectors(self, client):
        login_resp = client.post("/api/v1/auth/demo-login")
        token = login_resp.json()["access_token"]

        response = client.get("/api/v1/admin/connectors", headers={"Authorization": f"Bearer {token}"})
        assert response.status_code == 200
        data = response.json()
        assert isinstance(data, list)
        assert len(data) >= 2
        names = {c["name"] for c in data}
        assert "nyc_socrata" in names
        assert "egypt_mock" in names


class TestHealthEndpoint:
    """Test health check."""

    def test_health_check(self, client):
        response = client.get("/health")
        assert response.status_code == 200
        data = response.json()
        assert data["status"] == "ok"
        assert "db_backend" in data
        assert "llm_mode" in data
        assert "table_counts" in data


if __name__ == "__main__":
    pytest.main([__file__, "-v"])