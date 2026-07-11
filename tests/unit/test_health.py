from fastapi.testclient import TestClient

from incident.main import create_app


def test_health_endpoint():
    client = TestClient(create_app())
    response = client.get("/health")
    assert response.status_code == 200
    assert response.json() == {"status": "healthy"}


def test_ready_endpoint():
    client = TestClient(create_app())
    response = client.get("/ready")
    assert response.status_code == 200
    assert response.json() == {"status": "ready"}


def test_request_id_header():
    client = TestClient(create_app())
    response = client.get("/health")
    assert "X-Request-ID" in response.headers
