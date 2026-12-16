"""Health endpoint tests."""

API = "/api/v1"


def test_root(client):
    response = client.get("/")
    assert response.status_code == 200
    assert response.json()["api"] == API


def test_health(client):
    response = client.get("/health")
    assert response.status_code == 200
    assert response.json()["status"] == "ok"


def test_health_v1(client):
    response = client.get(f"{API}/health")
    assert response.status_code == 200
    assert response.json()["version"] == "0.1.0"


def test_health_db(client):
    response = client.get(f"{API}/health/db")
    assert response.status_code == 200
    assert response.json()["database"] == "reachable"
