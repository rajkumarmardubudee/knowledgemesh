from fastapi import APIRouter

from knowledgemesh.code_intelligence.domain.models import (
    RegisterRepositoryRequest,
    RepositorySyncResult,
)
from knowledgemesh.core.dependencies import ContainerDep


router = APIRouter()


@router.post("/repositories/sync", response_model=RepositorySyncResult)
async def sync_repository(
    request: RegisterRepositoryRequest,
    container: ContainerDep,
) -> RepositorySyncResult:
    return await container.code_intelligence_service.sync_repository(request)
