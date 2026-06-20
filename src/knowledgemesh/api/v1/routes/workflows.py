from fastapi import APIRouter

from knowledgemesh.core.dependencies import ContainerDep
from knowledgemesh.workflows.domain.models import (
    KnowledgeMeshWorkflowRequest,
    KnowledgeMeshWorkflowResponse,
)


router = APIRouter()


@router.post("/knowledge/query", response_model=KnowledgeMeshWorkflowResponse)
async def run_knowledge_workflow(
    request: KnowledgeMeshWorkflowRequest,
    container: ContainerDep,
) -> KnowledgeMeshWorkflowResponse:
    return await container.workflow_service.answer(request)
