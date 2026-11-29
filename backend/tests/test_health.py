"""Tests for the basic backend setup (Phase 2)."""

from fastapi.testclient import TestClient

from app.main import app

client = TestClient(app)


def test_root_says_running():
    response = client.get("/")
    assert response.status_code == 200
    assert "running" in response.json()["message"]


def test_health_check_ok():
    response = client.get("/api/health")
    assert response.status_code == 200
    data = response.json()
    assert data["status"] == "ok"
    assert data["app"] == "ASTROMIND – LLM"
    assert isinstance(data["llm_configured"], bool)


def test_health_never_exposes_api_key():
    body = client.get("/api/health").text.lower()
    assert "api_key" not in body


def test_unknown_route_returns_404():
    assert client.get("/api/does-not-exist").status_code == 404


def test_cors_allows_frontend_origin():
    response = client.options(
        "/api/health",
        headers={
            "Origin": "http://localhost:5173",
            "Access-Control-Request-Method": "GET",
        },
    )
    assert response.headers.get("access-control-allow-origin") == "http://localhost:5173"
