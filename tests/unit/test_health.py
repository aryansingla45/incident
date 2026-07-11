from fastapi.testclient import TestClient

from incident.main import create_app


def test_health_endpoint():
    client = TestClient(create_app())
    response = client.get("/health")
    assert response.status_code == 200
    data = response.json()
    assert data["status"] == "healthy"
    assert "timestamp" in data


def test_ready_endpoint():
    client = TestClient(create_app())
    response = client.get("/ready")
    data = response.json()
    assert "status" in data
    assert "checks" in data
    # Without local Postgres/Redis, readiness may be 503 — structure is what matters
    assert data["status"] in ("ready", "not_ready")


def test_request_id_header():
    client = TestClient(create_app())
    response = client.get("/health")
    assert "X-Request-ID" in response.headers
