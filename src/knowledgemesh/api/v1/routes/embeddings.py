from fastapi import APIRouter

from knowledgemesh.core.dependencies import ContainerDep
from knowledgemesh.embeddings.domain.models import EmbeddingRequest, EmbeddingResponse


router = APIRouter()


@router.post("", response_model=EmbeddingResponse)
async def create_embeddings(
    request: EmbeddingRequest,
    container: ContainerDep,
) -> EmbeddingResponse:
    return await container.embedding_service.embed(request)
