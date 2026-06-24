import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient
from pathlib import Path
from unittest.mock import patch, AsyncMock
from app.api import auth, videos, hotspots, compliance
from app.db.json_db import JSONDatabase


@pytest.fixture
def app(tmp_path: Path):
    app = FastAPI()
    db = JSONDatabase(str(tmp_path / "api_test.json"))
    app.state.db = db
    app.include_router(videos.router, prefix="/api/videos")
    app.include_router(hotspots.router, prefix="/api/hotspots")
    app.include_router(compliance.router, prefix="/api/compliance")
    return app


@pytest.fixture
def client(app):
    return TestClient(app)


def get_test_headers():
    return {"X-API-Token": "video-heat-default-token"}


class TestVideoRoutes:
    def test_list_videos(self, client):
        response = client.get("/api/videos", headers=get_test_headers())
        assert response.status_code == 200
        assert "items" in response.json()

    def test_get_video_not_found(self, client):
        response = client.get("/api/videos/nonexistent", headers=get_test_headers())
        assert response.status_code == 404

    def test_generate_video(self, client):
        with patch("app.services.video_service.VideoEngine") as MockEngine:
            instance = MockEngine.return_value
            instance.generate = AsyncMock(return_value=Path("/tmp/test.mp4"))
            response = client.post(
                "/api/videos/generate",
                json={"script": "测试脚本。今天天气真好。"},
                headers=get_test_headers(),
            )
        assert response.status_code == 200
        data = response.json()
        assert data["status"] in ("generating", "completed", "failed")

    def test_generate_video_missing_script(self, client):
        response = client.post(
            "/api/videos/generate",
            json={},
            headers=get_test_headers(),
        )
        assert response.status_code == 422

    def test_delete_video_not_found(self, client):
        response = client.delete("/api/videos/nonexistent", headers=get_test_headers())
        assert response.status_code == 404


class TestHotspotRoutes:
    def test_list_hotspots(self, client):
        response = client.get("/api/hotspots", headers=get_test_headers())
        assert response.status_code == 200


class TestComplianceRoutes:
    def test_check_compliance_not_found(self, client):
        response = client.post(
            "/api/compliance/check",
            json={"video_id": "nonexistent"},
            headers=get_test_headers(),
        )
        assert response.status_code == 404
