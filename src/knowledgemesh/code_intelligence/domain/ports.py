from pathlib import Path
from typing import Protocol

from knowledgemesh.code_intelligence.domain.models import (
    AnalyzedFile,
    RegisterRepositoryRequest,
    RepositorySyncResult,
)


class RepositoryClient(Protocol):
    async def sync(self, request: RegisterRepositoryRequest) -> tuple[Path, str]:
        """Clone or update a repository and return local path and current commit SHA."""

    async def changed_paths(
        self,
        repository_path: Path,
        previous_commit_sha: str | None,
        current_commit_sha: str,
    ) -> tuple[set[str] | None, set[str]]:
        """Return changed and deleted paths.

        Changed paths are None when a full scan is needed.
        """


class CodeAnalyzer(Protocol):
    async def analyze_repository(
        self,
        request: RegisterRepositoryRequest,
        repository_path: Path,
        commit_sha: str,
        include_paths: set[str] | None = None,
    ) -> list[AnalyzedFile]:
        """Analyze source files in a repository."""


class CodeIntelligenceRepository(Protocol):
    async def create_index(self) -> None:
        """Create backing index if needed."""

    async def get_file_hashes(
        self,
        tenant_id: str,
        repository_id: str,
    ) -> dict[str, str]:
        """Return latest indexed content hashes by repository path."""

    async def delete_paths(
        self,
        tenant_id: str,
        repository_id: str,
        paths: set[str],
    ) -> None:
        """Delete all indexed entities for repository paths."""

    async def index_analysis(
        self,
        analyzed_files: list[AnalyzedFile],
        result: RepositorySyncResult,
    ) -> None:
        """Store analyzed files and extracted relationships."""
