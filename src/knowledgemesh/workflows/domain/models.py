from datetime import UTC, datetime
from enum import StrEnum
from typing import Any, TypedDict
from uuid import uuid4

from pydantic import BaseModel, ConfigDict, Field

from knowledgemesh.retrieval.domain.models import SearchMode


class WorkflowStatus(StrEnum):
    COMPLETED = "completed"
    PARTIAL = "partial"
    FAILED = "failed"


class AgentName(StrEnum):
    QUERY_UNDERSTANDING = "query_understanding"
    RETRIEVAL_PLANNER = "retrieval_planner"
    KNOWLEDGE_RETRIEVER = "knowledge_retriever"
    CODE_INTELLIGENCE = "code_intelligence"
    SUMMARIZATION = "summarization"
    RESPONSE = "response"


class KnowledgeMeshWorkflowRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    tenant_id: str = Field(min_length=1)
    query: str = Field(min_length=1)
    acl_subjects: list[str] = Field(default_factory=list)
    source_ids: list[str] = Field(default_factory=list)
    document_ids: list[str] = Field(default_factory=list)
    tags: list[str] = Field(default_factory=list)
    metadata: dict[str, str | int | float | bool] = Field(default_factory=dict)
    repository_ids: list[str] = Field(default_factory=list)
    include_code: bool = True
    search_mode: SearchMode = SearchMode.BM25
    size: int = Field(default=8, ge=1, le=25)
    checkpoint_thread_id: str = Field(default_factory=lambda: str(uuid4()))


class AgentTrace(BaseModel):
    model_config = ConfigDict(extra="forbid")

    agent: AgentName
    attempts: int = 1
    started_at: datetime
    finished_at: datetime
    status: str
    error: str | None = None


class CodeEvidence(BaseModel):
    model_config = ConfigDict(extra="forbid")

    entity_type: str
    repository_id: str
    repository_name: str | None = None
    path: str
    language: str | None = None
    name: str | None = None
    kind: str | None = None
    route: str | None = None
    method: str | None = None
    content: str | None = None
    score: float | None = None


class KnowledgeMeshWorkflowResponse(BaseModel):
    model_config = ConfigDict(extra="forbid")

    status: WorkflowStatus
    query: str
    answer: str
    summary: str
    citations: list[dict[str, Any]] = Field(default_factory=list)
    code_evidence: list[CodeEvidence] = Field(default_factory=list)
    plan: dict[str, Any] = Field(default_factory=dict)
    errors: list[str] = Field(default_factory=list)
    checkpoint_thread_id: str
    traces: list[AgentTrace] = Field(default_factory=list)
    completed_at: datetime = Field(default_factory=lambda: datetime.now(tz=UTC))


class KnowledgeMeshWorkflowState(TypedDict, total=False):
    request: dict[str, Any]
    query: str
    understood_query: dict[str, Any]
    retrieval_plan: dict[str, Any]
    retrieval_context: dict[str, Any]
    code_evidence: list[dict[str, Any]]
    summary: str
    answer: str
    citations: list[dict[str, Any]]
    errors: list[str]
    retry_counts: dict[str, int]
    traces: list[dict[str, Any]]
    checkpoint_thread_id: str
