from datetime import UTC, datetime

import pytest
from fastapi.testclient import TestClient

from knowledgemesh.core.config import Settings
from knowledgemesh.ingestion.domain.models import (
    DocumentFormat,
    IngestDocumentRequest,
    IngestionResult,
    IngestionStatus,
)
from knowledgemesh.main import create_app


class FakeIngestionService:
    def __init__(self) -> None:
        self.requests: list[IngestDocumentRequest] = []

    async def ingest_document(self, request: IngestDocumentRequest) -> IngestionResult:
        self.requests.append(request)
        now = datetime.now(tz=UTC)
        return IngestionResult(
            status=IngestionStatus.COMPLETED,
            tenant_id=request.tenant_id,
            document_id=request.document_id or "doc-test",
            filename=request.filename,
            format=request.format or DocumentFormat.TXT,
            chunks_indexed=1,
            metadata={"source_type": request.source_type},
            started_at=now,
            completed_at=now,
        )


class FakeIntegrationContainer:
    def __init__(self, settings: Settings) -> None:
        self.settings = settings
        self.ingestion_service = FakeIngestionService()

    def readiness_checks(self) -> list[object]:
        return []

    async def close(self) -> None:
        return None


@pytest.mark.integration
def test_ingestion_api_flow_uses_application_service() -> None:
    settings = Settings(
        environment="test",
        telemetry_enabled=False,
        metrics_enabled=False,
        auth_enabled=False,
    )
    app = create_app(settings)
    fake_container = FakeIntegrationContainer(settings)
    app.state.container = fake_container

    with TestClient(app) as client:
        response = client.post(
            "/api/v1/ingestion/documents",
            json={
                "tenant_id": "tenant-a",
                "filename": "runbook.txt",
                "content_base64": "UmVzdGFydCB0aGUgQVBJ",
                "format": "txt",
                "acl_subjects": ["group:sre"],
                "tags": ["incident"],
            },
        )

    assert response.status_code == 200
    body = response.json()
    assert body["status"] == "completed"
    assert body["tenant_id"] == "tenant-a"
    assert body["chunks_indexed"] == 1
    assert fake_container.ingestion_service.requests[0].filename == "runbook.txt"
