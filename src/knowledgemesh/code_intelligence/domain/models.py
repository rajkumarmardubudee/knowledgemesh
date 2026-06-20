from datetime import UTC, datetime
from enum import StrEnum
from typing import Any

from pydantic import BaseModel, ConfigDict, Field


class RepositoryProvider(StrEnum):
    GITLAB = "gitlab"
    LOCAL = "local"


class CodeLanguage(StrEnum):
    PYTHON = "python"
    TYPESCRIPT = "typescript"
    JAVASCRIPT = "javascript"
    JAVA = "java"
    GO = "go"
    MARKDOWN = "markdown"
    UNKNOWN = "unknown"


class RegisterRepositoryRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    tenant_id: str = Field(min_length=1)
    repository_id: str = Field(min_length=1)
    name: str = Field(min_length=1)
    clone_url: str | None = None
    local_path: str | None = None
    provider: RepositoryProvider = RepositoryProvider.GITLAB
    default_branch: str = "main"
    previous_commit_sha: str | None = None
    acl_subjects: list[str] = Field(default_factory=list)
    metadata: dict[str, Any] = Field(default_factory=dict)


class GitLabProjectRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    project_id: str


class RepositorySyncResult(BaseModel):
    model_config = ConfigDict(extra="forbid")

    tenant_id: str
    repository_id: str
    name: str
    branch: str
    commit_sha: str
    previous_commit_sha: str | None = None
    files_seen: int
    files_indexed: int
    files_deleted: int = 0
    files_skipped: int = 0
    symbols_indexed: int
    dependencies_indexed: int
    api_mappings_indexed: int
    indexed_at: datetime = Field(default_factory=lambda: datetime.now(tz=UTC))


class SourceFile(BaseModel):
    model_config = ConfigDict(extra="forbid")

    tenant_id: str
    repository_id: str
    repository_name: str
    branch: str
    commit_sha: str
    path: str
    language: CodeLanguage
    content: str
    content_sha256: str
    size_bytes: int
    acl_subjects: list[str] = Field(default_factory=list)
    metadata: dict[str, Any] = Field(default_factory=dict)


class CodeSymbol(BaseModel):
    model_config = ConfigDict(extra="forbid")

    name: str
    kind: str
    path: str
    language: CodeLanguage
    start_line: int
    end_line: int
    signature: str | None = None


class CodeDependency(BaseModel):
    model_config = ConfigDict(extra="forbid")

    name: str
    kind: str
    path: str
    language: CodeLanguage
    line: int


class ApiMapping(BaseModel):
    model_config = ConfigDict(extra="forbid")

    method: str
    route: str
    handler: str | None
    path: str
    language: CodeLanguage
    line: int


class AnalyzedFile(BaseModel):
    model_config = ConfigDict(extra="forbid")

    source_file: SourceFile
    symbols: list[CodeSymbol] = Field(default_factory=list)
    dependencies: list[CodeDependency] = Field(default_factory=list)
    api_mappings: list[ApiMapping] = Field(default_factory=list)
