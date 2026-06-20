from datetime import UTC, datetime
from enum import StrEnum
from typing import Any

from pydantic import BaseModel, ConfigDict, Field, field_validator


class SearchMode(StrEnum):
    BM25 = "bm25"
    VECTOR = "vector"
    HYBRID = "hybrid"


class DocumentChunk(BaseModel):
    model_config = ConfigDict(extra="forbid")

    tenant_id: str = Field(min_length=1)
    document_id: str = Field(min_length=1)
    chunk_id: str = Field(min_length=1)
    content: str = Field(min_length=1)
    content_vector: list[float] | None = None
    title: str | None = None
    source_id: str | None = None
    source_type: str | None = None
    acl_subjects: list[str] = Field(default_factory=list)
    tags: list[str] = Field(default_factory=list)
    classification: str | None = None
    citation_url: str | None = None
    metadata: dict[str, Any] = Field(default_factory=dict)
    created_at: datetime = Field(default_factory=lambda: datetime.now(tz=UTC))
    updated_at: datetime = Field(default_factory=lambda: datetime.now(tz=UTC))


class MetadataFilter(BaseModel):
    model_config = ConfigDict(extra="forbid")

    tenant_id: str = Field(min_length=1)
    acl_subjects: list[str] = Field(default_factory=list)
    source_ids: list[str] = Field(default_factory=list)
    document_ids: list[str] = Field(default_factory=list)
    source_types: list[str] = Field(default_factory=list)
    tags: list[str] = Field(default_factory=list)
    classifications: list[str] = Field(default_factory=list)
    metadata: dict[str, str | int | float | bool] = Field(default_factory=dict)


class SearchRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    query: str = Field(min_length=1)
    mode: SearchMode = SearchMode.HYBRID
    filters: MetadataFilter
    query_vector: list[float] | None = None
    size: int = Field(default=10, ge=1, le=100)
    bm25_boost: float = Field(default=1.0, ge=0.0)
    vector_boost: float = Field(default=1.0, ge=0.0)

    @field_validator("query_vector")
    @classmethod
    def vector_must_not_be_empty(cls, value: list[float] | None) -> list[float] | None:
        if value is not None and not value:
            raise ValueError("query_vector must not be empty when provided")
        return value


class SearchHit(BaseModel):
    model_config = ConfigDict(extra="forbid")

    tenant_id: str
    document_id: str
    chunk_id: str
    content: str
    score: float
    title: str | None = None
    source_id: str | None = None
    source_type: str | None = None
    tags: list[str] = Field(default_factory=list)
    classification: str | None = None
    citation_url: str | None = None
    metadata: dict[str, Any] = Field(default_factory=dict)


class SearchResponse(BaseModel):
    model_config = ConfigDict(extra="forbid")

    mode: SearchMode
    took_ms: int | None = None
    total: int
    hits: list[SearchHit]


class RetrievalContext(BaseModel):
    model_config = ConfigDict(extra="forbid")

    query: str
    chunks: list[SearchHit]
    citations: list[dict[str, Any]]


class RerankStrategy(StrEnum):
    NONE = "none"
    KEYWORD_OVERLAP = "keyword_overlap"
    RECIPROCAL_RANK_FUSION = "reciprocal_rank_fusion"


class CompressionStrategy(StrEnum):
    NONE = "none"
    EXTRACTIVE = "extractive"


class RagPipelineRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    query: str = Field(min_length=1)
    filters: MetadataFilter
    mode: SearchMode = SearchMode.HYBRID
    size: int = Field(default=8, ge=1, le=50)
    candidate_size: int = Field(default=30, ge=1, le=200)
    rerank_strategy: RerankStrategy = RerankStrategy.KEYWORD_OVERLAP
    compression_strategy: CompressionStrategy = CompressionStrategy.EXTRACTIVE
    max_context_chars: int = Field(default=6000, ge=500, le=30000)
    max_chunk_chars: int = Field(default=1200, ge=200, le=5000)
    include_raw_hits: bool = False


class Citation(BaseModel):
    model_config = ConfigDict(extra="forbid")

    citation_id: str
    document_id: str
    chunk_id: str
    title: str | None = None
    citation_url: str | None = None
    source_id: str | None = None
    source_type: str | None = None
    score: float
    metadata: dict[str, Any] = Field(default_factory=dict)


class CompressedContextChunk(BaseModel):
    model_config = ConfigDict(extra="forbid")

    citation_id: str
    document_id: str
    chunk_id: str
    content: str
    original_score: float
    rerank_score: float
    title: str | None = None


class RagPipelineResponse(BaseModel):
    model_config = ConfigDict(extra="forbid")

    query: str
    mode: SearchMode
    total_candidates: int
    returned_chunks: int
    context: str
    chunks: list[CompressedContextChunk]
    citations: list[Citation]
    raw_hits: list[SearchHit] = Field(default_factory=list)
    took_ms: int | None = None
