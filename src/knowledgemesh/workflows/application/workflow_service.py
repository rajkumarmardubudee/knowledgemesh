from typing import Any

from knowledgemesh.core.config import Settings
from knowledgemesh.retrieval.application.retrieval_service import RetrievalService
from knowledgemesh.workflows.application.agents import (
    CodeIntelligenceAgent,
    CodeSearchRepository,
    KnowledgeRetriever,
    QueryUnderstandingAgent,
    ResponseAgent,
    RetrievalPlanner,
    SummarizationAgent,
)
from knowledgemesh.workflows.domain.models import (
    AgentName,
    AgentTrace,
    CodeEvidence,
    KnowledgeMeshWorkflowRequest,
    KnowledgeMeshWorkflowResponse,
    WorkflowStatus,
)
from knowledgemesh.workflows.infrastructure.langgraph_workflow import (
    KnowledgeMeshLangGraphWorkflow,
)


class KnowledgeMeshWorkflowService:
    def __init__(
        self,
        *,
        settings: Settings,
        retrieval_service: RetrievalService,
        code_repository: CodeSearchRepository,
    ) -> None:
        self._settings = settings
        self._workflow = KnowledgeMeshLangGraphWorkflow(
            settings=settings,
            agents={
                AgentName.QUERY_UNDERSTANDING: QueryUnderstandingAgent(),
                AgentName.RETRIEVAL_PLANNER: RetrievalPlanner(),
                AgentName.KNOWLEDGE_RETRIEVER: KnowledgeRetriever(retrieval_service),
                AgentName.CODE_INTELLIGENCE: CodeIntelligenceAgent(code_repository),
                AgentName.SUMMARIZATION: SummarizationAgent(),
                AgentName.RESPONSE: ResponseAgent(),
            },
        )

    async def answer(
        self,
        request: KnowledgeMeshWorkflowRequest,
    ) -> KnowledgeMeshWorkflowResponse:
        initial_state = {
            "request": request.model_dump(mode="json"),
            "query": request.query,
            "errors": [],
            "retry_counts": {},
            "traces": [],
            "checkpoint_thread_id": request.checkpoint_thread_id,
        }
        final_state = await self._workflow.ainvoke(
            initial_state,
            thread_id=request.checkpoint_thread_id,
        )

        errors = final_state.get("errors", [])
        answer = final_state.get("answer") or "The workflow did not produce an answer."
        summary = final_state.get("summary") or ""
        return KnowledgeMeshWorkflowResponse(
            status=self._status(errors, answer),
            query=final_state.get("query", request.query),
            answer=answer,
            summary=summary,
            citations=final_state.get("citations", []),
            code_evidence=[
                CodeEvidence.model_validate(item)
                for item in final_state.get("code_evidence", [])
            ],
            plan=final_state.get("retrieval_plan", {}),
            errors=errors,
            checkpoint_thread_id=request.checkpoint_thread_id,
            traces=[
                AgentTrace.model_validate(self._normalize_trace(trace))
                for trace in final_state.get("traces", [])
            ],
        )

    def _status(self, errors: list[str], answer: str) -> WorkflowStatus:
        if errors and answer:
            return WorkflowStatus.PARTIAL
        if errors:
            return WorkflowStatus.FAILED
        return WorkflowStatus.COMPLETED

    def _normalize_trace(self, trace: dict[str, Any]) -> dict[str, Any]:
        return {key: value for key, value in trace.items() if value is not None}
