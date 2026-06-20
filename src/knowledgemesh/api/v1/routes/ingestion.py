from fastapi import APIRouter

from knowledgemesh.core.dependencies import ContainerDep
from knowledgemesh.ingestion.domain.models import IngestDocumentRequest, IngestionResult


router = APIRouter()


@router.post("/documents", response_model=IngestionResult)
async def ingest_document(
    request: IngestDocumentRequest,
    container: ContainerDep,
) -> IngestionResult:
    return await container.ingestion_service.ingest_document(request)
