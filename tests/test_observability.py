from fastapi.testclient import TestClient

from knowledgemesh.core.config import Settings
from knowledgemesh.main import create_app


class PassingReadinessCheck:
    async def check(self) -> None:
        return None


class FakeContainer:
    def readiness_checks(self) -> list[PassingReadinessCheck]:
        return [PassingReadinessCheck()]

    async def close(self) -> None:
        return None


def test_metrics_endpoint_exports_http_metrics() -> None:
    app = create_app(Settings(telemetry_enabled=False, metrics_enabled=True))

    with TestClient(app) as client:
        health_response = client.get("/api/v1/health")
        metrics_response = client.get("/metrics")

    assert health_response.status_code == 200
    assert metrics_response.status_code == 200
    assert "km_http_requests_total" in metrics_response.text
    assert 'route="/api/v1/health"' in metrics_response.text


def test_readiness_endpoint_reports_check_details() -> None:
    app = create_app(Settings(telemetry_enabled=False, metrics_enabled=False))
    app.state.container = FakeContainer()

    with TestClient(app) as client:
        response = client.get("/api/v1/health/ready")

    assert response.status_code == 200
    payload = response.json()
    assert payload["status"] == "ok"
    assert payload["checks"][0]["name"] == "PassingReadinessCheck"
    assert payload["checks"][0]["status"] == "ok"
