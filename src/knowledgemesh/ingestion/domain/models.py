from datetime import UTC, datetime
from enum import StrEnum
from typing import Any

from pydantic import BaseModel, ConfigDict, Field, field_validator


class DocumentFormat(StrEnum):
    PDF = "pdf"
    DOCX = "docx"
    TXT = "txt"
    MARKDOWN = "markdown"


class IngestionStatus(StrEnum):
    COMPLETED = "completed"
    FAILED = "failed"


class IngestDocumentRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    tenant_id: str = Field(min_length=1)
    document_id: str | None = None
    source_id: str | None = None
    source_type: str = "upload"
    filename: str = Field(min_length=1)
    content_base64: str = Field(min_length=1)
    format: DocumentFormat | None = None
    acl_subjects: list[str] = Field(default_factory=list)
    tags: list[str] = Field(default_factory=list)
    classification: str | None = None
    citation_url: str | None = None
    metadata: dict[str, Any] = Field(default_factory=dict)

    @field_validator("acl_subjects", "tags")
    @classmethod
    def remove_blank_values(cls, values: list[str]) -> list[str]:
        return [value.strip() for value in values if value.strip()]


class ParsedDocument(BaseModel):
    model_config = ConfigDict(extra="forbid")

    text: str
    title: str | None = None
    page_count: int | None = None
    author: str | None = None
    parser_name: str
    metadata: dict[str, Any] = Field(default_factory=dict)


class TextChunk(BaseModel):
    model_config = ConfigDict(extra="forbid")

    chunk_id: str
    content: str
    start_offset: int
    end_offset: int
    ordinal: int


class IngestionResult(BaseModel):
    model_config = ConfigDict(extra="forbid")

    status: IngestionStatus
    tenant_id: str
    document_id: str
    filename: str
    format: DocumentFormat
    chunks_indexed: int
    metadata: dict[str, Any] = Field(default_factory=dict)
    started_at: datetime
    completed_at: datetime = Field(default_factory=lambda: datetime.now(tz=UTC))
