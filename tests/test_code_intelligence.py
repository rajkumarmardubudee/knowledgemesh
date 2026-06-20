import asyncio
import hashlib
from dataclasses import dataclass, field
from pathlib import Path

from knowledgemesh.code_intelligence.application.code_intelligence_service import (
    CodeIntelligenceService,
)
from knowledgemesh.code_intelligence.domain.models import (
    AnalyzedFile,
    CodeLanguage,
    RegisterRepositoryRequest,
    RepositoryProvider,
    SourceFile,
)
from knowledgemesh.code_intelligence.infrastructure.gitlab_client import GitLabClient
from knowledgemesh.code_intelligence.infrastructure.parsers import SourceCodeAnalyzer
from knowledgemesh.core.config import Settings


def test_python_analysis_extracts_symbols_dependencies_and_routes() -> None:
    analyzer = SourceCodeAnalyzer(Settings())
    content = """
from fastapi import APIRouter
import os, sys

router = APIRouter()

class WidgetService:
    pass

@router.get("/widgets")
async def list_widgets():
    return []
"""

    symbols = analyzer.extract_symbols(content, "app/api.py", CodeLanguage.PYTHON)
    dependencies = analyzer.extract_dependencies(content, "app/api.py", CodeLanguage.PYTHON)
    api_mappings = analyzer.extract_api_mappings(content, "app/api.py", CodeLanguage.PYTHON)

    assert {symbol.name for symbol in symbols} >= {"WidgetService", "list_widgets"}
    assert {dependency.name for dependency in dependencies} >= {"fastapi", "os", "sys"}
    assert api_mappings[0].method == "GET"
    assert api_mappings[0].route == "/widgets"
    assert api_mappings[0].handler == "list_widgets"


def test_typescript_analysis_extracts_dependencies_and_express_routes() -> None:
    analyzer = SourceCodeAnalyzer(Settings())
    content = """
import express from "express";
const router = express.Router();
function listWidgets(req, res) { res.json([]); }
router.post("/widgets", listWidgets);
"""

    symbols = analyzer.extract_symbols(content, "src/routes.ts", CodeLanguage.TYPESCRIPT)
    dependencies = analyzer.extract_dependencies(content, "src/routes.ts", CodeLanguage.TYPESCRIPT)
    api_mappings = analyzer.extract_api_mappings(content, "src/routes.ts", CodeLanguage.TYPESCRIPT)

    assert any(symbol.name == "listWidgets" for symbol in symbols)
    assert dependencies[0].name == "express"
    assert api_mappings[0].method == "POST"
    assert api_mappings[0].route == "/widgets"
    assert api_mappings[0].handler == "listWidgets"


def test_analyzer_honors_incremental_include_paths(tmp_path: Path) -> None:
    asyncio.run(_test_analyzer_honors_incremental_include_paths(tmp_path))


async def _test_analyzer_honors_incremental_include_paths(tmp_path: Path) -> None:
    (tmp_path / "changed.py").write_text("def changed():\n    pass\n", encoding="utf-8")
    (tmp_path / "unchanged.py").write_text("def unchanged():\n    pass\n", encoding="utf-8")
    analyzer = SourceCodeAnalyzer(Settings())

    analyzed = await analyzer.analyze_repository(
        request=RegisterRepositoryRequest(
            tenant_id="tenant-a",
            repository_id="repo-a",
            name="repo-a",
            provider=RepositoryProvider.LOCAL,
            local_path=str(tmp_path),
        ),
        repository_path=tmp_path,
        commit_sha="commit-2",
        include_paths={"changed.py"},
    )

    assert [item.source_file.path for item in analyzed] == ["changed.py"]


def test_service_indexes_only_changed_content_and_deletes_removed_paths(tmp_path: Path) -> None:
    asyncio.run(_test_service_incremental_sync(tmp_path))


async def _test_service_incremental_sync(tmp_path: Path) -> None:
    settings = Settings()
    repository = FakeCodeRepository(existing_hashes={"same.py": _sha("same")})
    service = CodeIntelligenceService(
        settings=settings,
        git_repository_client=FakeRepositoryClient(tmp_path),
        gitlab_client=GitLabClient(settings),
        analyzer=FakeAnalyzer(),
        repository=repository,
    )

    result = await service.sync_repository(
        RegisterRepositoryRequest(
            tenant_id="tenant-a",
            repository_id="repo-a",
            name="repo-a",
            provider=RepositoryProvider.LOCAL,
            local_path=str(tmp_path),
            previous_commit_sha="commit-1",
        )
    )

    assert result.commit_sha == "commit-2"
    assert result.files_seen == 2
    assert result.files_indexed == 1
    assert result.files_skipped == 1
    assert result.files_deleted == 1
    assert repository.deleted_paths == {"old.py", "changed.py"}
    assert [item.source_file.path for item in repository.indexed_files] == ["changed.py"]


def _source_file(path: str, content: str) -> SourceFile:
    return SourceFile(
        tenant_id="tenant-a",
        repository_id="repo-a",
        repository_name="repo-a",
        branch="main",
        commit_sha="commit-2",
        path=path,
        language=CodeLanguage.PYTHON,
        content=content,
        content_sha256=_sha(content),
        size_bytes=len(content.encode("utf-8")),
    )


def _sha(content: str) -> str:
    return hashlib.sha256(content.encode("utf-8")).hexdigest()


@dataclass
class FakeRepositoryClient:
    repository_path: Path

    async def sync(self, request: RegisterRepositoryRequest) -> tuple[Path, str]:
        return self.repository_path, "commit-2"

    async def changed_paths(
        self,
        repository_path: Path,
        previous_commit_sha: str | None,
        current_commit_sha: str,
    ) -> tuple[set[str] | None, set[str]]:
        return {"changed.py", "same.py"}, {"old.py"}


class FakeAnalyzer:
    async def analyze_repository(
        self,
        request: RegisterRepositoryRequest,
        repository_path: Path,
        commit_sha: str,
        include_paths: set[str] | None = None,
    ) -> list[AnalyzedFile]:
        assert include_paths == {"changed.py", "same.py"}
        return [
            AnalyzedFile(source_file=_source_file("changed.py", "changed")),
            AnalyzedFile(source_file=_source_file("same.py", "same")),
        ]


@dataclass
class FakeCodeRepository:
    existing_hashes: dict[str, str]
    deleted_paths: set[str] = field(default_factory=set)
    indexed_files: list[AnalyzedFile] = field(default_factory=list)
    index_created: bool = False

    async def create_index(self) -> None:
        self.index_created = True

    async def get_file_hashes(self, tenant_id: str, repository_id: str) -> dict[str, str]:
        return self.existing_hashes

    async def delete_paths(self, tenant_id: str, repository_id: str, paths: set[str]) -> None:
        self.deleted_paths.update(paths)

    async def index_analysis(self, analyzed_files: list[AnalyzedFile], result: object) -> None:
        self.deleted_paths.update(item.source_file.path for item in analyzed_files)
        self.indexed_files.extend(analyzed_files)
