import pytest
from fastapi.testclient import TestClient
from app.main import app


@pytest.fixture
def client():
    return TestClient(app)


class TestMainApp:
    def test_auth_verify_valid_token(self, client):
        response = client.post(
            "/api/auth/verify",
            headers={"X-API-Token": "video-heat-default-token"},
        )
        assert response.status_code == 200
        assert response.json() == {"ok": True}

    def test_auth_verify_invalid_token(self, client):
        response = client.post(
            "/api/auth/verify",
            headers={"X-API-Token": "wrong"},
        )
        assert response.status_code == 401

    def test_health_check(self, client):
        response = client.get("/health")
        assert response.status_code == 200
        assert response.json() == {"status": "ok"}

    def test_videos_route_exists(self, client):
        response = client.get(
            "/api/videos", headers={"X-API-Token": "video-heat-default-token"}
        )
        assert response.status_code == 200
