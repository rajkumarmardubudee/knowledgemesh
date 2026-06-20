import pytest
from fastapi.testclient import TestClient


@pytest.mark.api
def test_health_contract(client: TestClient) -> None:
    response = client.get("/api/v1/health")

    assert response.status_code == 200
    assert response.json() == {
        "status": "ok",
        "service": "KnowledgeMesh API",
        "version": "0.1.0",
        "environment": "test",
        "checked_at": response.json()["checked_at"],
        "checks": [],
    }


@pytest.mark.api
def test_auth_status_contract(client: TestClient) -> None:
    response = client.get("/api/v1/auth/status")

    assert response.status_code == 200
    assert response.json() == {
        "enabled": False,
        "issuer": None,
        "audience": None,
        "oidc_enabled": False,
    }


@pytest.mark.api
def test_validation_errors_include_request_id(client: TestClient) -> None:
    response = client.post("/api/v1/ingestion/documents", json={})

    assert response.status_code == 422
    body = response.json()
    assert body["error"]["code"] == "validation_error"
    assert body["error"]["request_id"] is not None
