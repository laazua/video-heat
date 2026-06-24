import pytest
from fastapi import FastAPI, Depends
from fastapi.testclient import TestClient
from app.api.auth import verify_token


@pytest.fixture
def app():
    app = FastAPI()
    @app.get("/test-auth")
    def test_route(_=Depends(verify_token)):
        return {"ok": True}
    return app


@pytest.fixture
def client(app):
    return TestClient(app)


def test_valid_token(client):
    """验证正确 Token 通过认证"""
    response = client.get("/test-auth", headers={"X-API-Token": "video-heat-default-token"})
    assert response.status_code == 200
    assert response.json() == {"ok": True}


def test_invalid_token(client):
    """验证错误 Token 返回 401"""
    response = client.get("/test-auth", headers={"X-API-Token": "wrong-token"})
    assert response.status_code == 401
    assert response.json()["detail"] == "Invalid token"


def test_missing_token(client):
    """验证缺少 Token 返回 422（FastAPI 默认校验错误）"""
    response = client.get("/test-auth")
    assert response.status_code == 422
