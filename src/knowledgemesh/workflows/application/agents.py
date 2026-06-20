import re
from typing import Any, Protocol

from knowledgemesh.retrieval.application.retrieval_service import RetrievalService
from knowledgemesh.retrieval.domain.models import MetadataFilter, SearchRequest
from knowledgemesh.workflows.domain.models import KnowledgeMeshWorkflowRequest


class CodeSearchRepository(Protocol):
    async def search_code(
        self,
        *,
        tenant_id: str,
        query: str,
        repository_ids: list[str],
        acl_subjects: list[str],
        size: int,
    ) -> list[dict[str, Any]]:
        """Search indexed source-code intelligence evidence."""


class QueryUnderstandingAgent:
    async def __call__(self, state: dict[str, Any]) -> dict[str, Any]:
        request = KnowledgeMeshWorkflowRequest.model_validate(state["request"])
        normalized = " ".join(request.query.split())
        keywords = self._keywords(normalized)

        return {
            "query": normalized,
            "understood_query": {
                "original_query": request.query,
                "normalized_query": normalized,
                "keywords": keywords,
                "intent": self._intent(normalized),
                "needs_code": request.include_code and self._needs_code(normalized),
            },
        }

    def _keywords(self, query: str) -> list[str]:
        words = re.findall(r"[A-Za-z][A-Za-z0-9_./-]{2,}", query.lower())
        ignored = {"the", "and", "for", "with", "from", "that", "this", "how", "what"}
        return [word for word in words if word not in ignored][:12]

    def _intent(self, query: str) -> str:
        lowered = query.lower()
        if any(term in lowered for term in ["api", "endpoint", "route"]):
            return "api_lookup"
        if any(term in lowered for term in ["class", "function", "dependency", "import"]):
            return "code_lookup"
        if any(term in lowered for term in ["summarize", "overview", "explain"]):
            return "summary"
        return "question_answering"

    def _needs_code(self, query: str) -> bool:
        code_terms = {
            "api",
            "class",
            "code",
            "dependency",
            "endpoint",
            "function",
            "import",
            "method",
            "repository",
            "route",
            "service",
        }
        lowered = query.lower()
        return any(term in lowered for term in code_terms)


class RetrievalPlanner:
    async def __call__(self, state: dict[str, Any]) -> dict[str, Any]:
        request = KnowledgeMeshWorkflowRequest.model_validate(state["request"])
        understood = state.get("understood_query", {})
        keywords = understood.get("keywords") or []

        filters = MetadataFilter(
            tenant_id=request.tenant_id,
            acl_subjects=request.acl_subjects,
            source_ids=request.source_ids,
            document_ids=request.document_ids,
            tags=request.tags,
            metadata=request.metadata,
        )
        search_request = SearchRequest(
            query=state.get("query", request.query),
            mode=request.search_mode,
            filters=filters,
            size=request.size,
        )

        return {
            "retrieval_plan": {
                "search": search_request.model_dump(mode="json"),
                "keywords": keywords,
                "include_code": request.include_code and understood.get("needs_code", False),
                "repository_ids": request.repository_ids,
            }
        }


class KnowledgeRetriever:
    def __init__(self, retrieval_service: RetrievalService) -> None:
        self._retrieval_service = retrieval_service

    async def __call__(self, state: dict[str, Any]) -> dict[str, Any]:
        plan = state["retrieval_plan"]
        request = SearchRequest.model_validate(plan["search"])
        context = await self._retrieval_service.build_context(request)
        return {
            "retrieval_context": context.model_dump(mode="json"),
            "citations": context.citations,
        }


class CodeIntelligenceAgent:
    def __init__(self, repository: CodeSearchRepository) -> None:
        self._repository = repository

    async def __call__(self, state: dict[str, Any]) -> dict[str, Any]:
        request = KnowledgeMeshWorkflowRequest.model_validate(state["request"])
        plan = state.get("retrieval_plan", {})
        if not plan.get("include_code", False):
            return {"code_evidence": []}

        evidence = await self._repository.search_code(
            tenant_id=request.tenant_id,
            query=state.get("query", request.query),
            repository_ids=plan.get("repository_ids", []),
            acl_subjects=request.acl_subjects,
            size=request.size,
        )
        return {"code_evidence": evidence}


class SummarizationAgent:
    async def __call__(self, state: dict[str, Any]) -> dict[str, Any]:
        context = state.get("retrieval_context", {})
        chunks = context.get("chunks", [])
        code_evidence = state.get("code_evidence", [])

        text_parts = [chunk.get("content", "") for chunk in chunks[:4]]
        code_parts = [self._format_code_evidence(item) for item in code_evidence[:4]]
        summary_parts = [part for part in [*text_parts, *code_parts] if part]

        if not summary_parts:
            summary = "No matching knowledge or code evidence was found."
        else:
            summary = "\n\n".join(summary_parts)

        return {"summary": summary[:4000]}

    def _format_code_evidence(self, item: dict[str, Any]) -> str:
        label = item.get("name") or item.get("route") or item.get("path")
        kind = item.get("kind") or item.get("entity_type", "code")
        path = item.get("path", "unknown")
        content = item.get("content") or ""
        return f"{kind} {label} in {path}\n{content}".strip()


class ResponseAgent:
    async def __call__(self, state: dict[str, Any]) -> dict[str, Any]:
        request = KnowledgeMeshWorkflowRequest.model_validate(state["request"])
        summary = state.get("summary") or "No answer could be generated."
        citations = state.get("citations", [])
        code_evidence = state.get("code_evidence", [])

        answer = self._compose_answer(
            query=request.query,
            summary=summary,
            citation_count=len(citations),
            code_count=len(code_evidence),
        )
        return {"answer": answer}

    def _compose_answer(
        self,
        *,
        query: str,
        summary: str,
        citation_count: int,
        code_count: int,
    ) -> str:
        evidence_line = (
            f"Used {citation_count} knowledge citation(s)"
            f" and {code_count} code intelligence result(s)."
        )
        return f"Query: {query}\n\n{summary}\n\n{evidence_line}"
