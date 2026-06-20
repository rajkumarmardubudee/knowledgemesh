from fastapi import APIRouter, status
from pydantic import BaseModel, ConfigDict

from knowledgemesh.core.dependencies import ContainerDep
from knowledgemesh.retrieval.domain.models import (
    DocumentChunk,
    RagPipelineRequest,
    RagPipelineResponse,
    RetrievalContext,
    SearchRequest,
    SearchResponse,
)


router = APIRouter()


class IndexStatusResponse(BaseModel):
    model_config = ConfigDict(extra="forbid")

    status: str
    index: str


@router.put(
    "/indices/document-chunks",
    response_model=IndexStatusResponse,
    status_code=status.HTTP_201_CREATED,
)
async def create_document_chunks_index(container: ContainerDep) -> IndexStatusResponse:
    await container.index_manager.create_document_chunks_index()
    return IndexStatusResponse(
        status="ready",
        index=container.index_manager.index_name,
    )


@router.post(
    "/documents/chunks",
    status_code=status.HTTP_202_ACCEPTED,
    response_model=IndexStatusResponse,
)
async def index_document_chunk(
    chunk: DocumentChunk,
    container: ContainerDep,
) -> IndexStatusResponse:
    await container.chunk_repository.index_chunk(chunk)
    return IndexStatusResponse(
        status="indexed",
        index=container.index_manager.index_name,
    )


@router.post("/search", response_model=SearchResponse)
async def search(
    request: SearchRequest,
    container: ContainerDep,
) -> SearchResponse:
    return await container.search_service.search(request)


@router.post("/context", response_model=RetrievalContext)
async def build_retrieval_context(
    request: SearchRequest,
    container: ContainerDep,
) -> RetrievalContext:
    return await container.retrieval_service.build_context(request)


@router.post("/rag", response_model=RagPipelineResponse)
async def enterprise_rag(
    request: RagPipelineRequest,
    container: ContainerDep,
) -> RagPipelineResponse:
    return await container.rag_pipeline.retrieve(request)
