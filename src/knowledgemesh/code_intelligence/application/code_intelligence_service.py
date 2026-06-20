import logging

from knowledgemesh.code_intelligence.domain.models import (
    RegisterRepositoryRequest,
    RepositoryProvider,
    RepositorySyncResult,
)
from knowledgemesh.code_intelligence.domain.ports import (
    CodeAnalyzer,
    CodeIntelligenceRepository,
    RepositoryClient,
)
from knowledgemesh.code_intelligence.infrastructure.gitlab_client import GitLabClient
from knowledgemesh.core.config import Settings
from knowledgemesh.core.exceptions import ApiError


class CodeIntelligenceService:
    def __init__(
        self,
        *,
        settings: Settings,
        git_repository_client: RepositoryClient,
        gitlab_client: GitLabClient,
        analyzer: CodeAnalyzer,
        repository: CodeIntelligenceRepository,
    ) -> None:
        self._settings = settings
        self._git_repository_client = git_repository_client
        self._gitlab_client = gitlab_client
        self._analyzer = analyzer
        self._repository = repository
        self._logger = logging.getLogger("knowledgemesh.code_intelligence")

    async def sync_repository(self, request: RegisterRepositoryRequest) -> RepositorySyncResult:
        if request.provider == RepositoryProvider.GITLAB and not request.clone_url:
            request = await self._enrich_gitlab_request(request)

        repository_path, commit_sha = await self._git_repository_client.sync(request)
        changed_paths, deleted_paths = await self._git_repository_client.changed_paths(
            repository_path=repository_path,
            previous_commit_sha=request.previous_commit_sha,
            current_commit_sha=commit_sha,
        )
        analyzed_files = await self._analyzer.analyze_repository(
            request=request,
            repository_path=repository_path,
            commit_sha=commit_sha,
            include_paths=changed_paths,
        )

        await self._repository.create_index()
        existing_hashes = await self._repository.get_file_hashes(
            tenant_id=request.tenant_id,
            repository_id=request.repository_id,
        )
        incremental_files = [
            item
            for item in analyzed_files
            if existing_hashes.get(item.source_file.path) != item.source_file.content_sha256
        ]

        result = RepositorySyncResult(
            tenant_id=request.tenant_id,
            repository_id=request.repository_id,
            name=request.name,
            branch=request.default_branch,
            commit_sha=commit_sha,
            previous_commit_sha=request.previous_commit_sha,
            files_seen=len(changed_paths) if changed_paths is not None else len(analyzed_files),
            files_indexed=len(incremental_files),
            files_deleted=len(deleted_paths),
            files_skipped=max(len(analyzed_files) - len(incremental_files), 0),
            symbols_indexed=sum(len(item.symbols) for item in incremental_files),
            dependencies_indexed=sum(len(item.dependencies) for item in incremental_files),
            api_mappings_indexed=sum(len(item.api_mappings) for item in incremental_files),
        )

        await self._repository.delete_paths(
            tenant_id=request.tenant_id,
            repository_id=request.repository_id,
            paths=deleted_paths,
        )
        await self._repository.index_analysis(incremental_files, result)

        self._logger.info(
            "Repository code intelligence sync completed",
            extra={
                "event": "code_intelligence_sync_completed",
                "tenant_id": request.tenant_id,
                "repository_id": request.repository_id,
                "commit_sha": commit_sha,
                "files_indexed": result.files_indexed,
            },
        )
        return result

    async def close(self) -> None:
        await self._gitlab_client.close()

    async def _enrich_gitlab_request(
        self,
        request: RegisterRepositoryRequest,
    ) -> RegisterRepositoryRequest:
        if not self._settings.gitlab_base_url:
            raise ApiError(
                code="gitlab_base_url_required",
                message=(
                    "KM_GITLAB_BASE_URL is required for GitLab repository sync "
                    "without clone_url."
                ),
                status_code=500,
            )

        project = await self._gitlab_client.get_project(request.repository_id)
        clone_url = project.get("http_url_to_repo") or project.get("ssh_url_to_repo")
        default_branch = project.get("default_branch") or request.default_branch
        name = project.get("path_with_namespace") or project.get("name") or request.name

        if not clone_url:
            raise ApiError(
                code="gitlab_clone_url_missing",
                message="GitLab project did not include a clone URL.",
                status_code=502,
            )

        return request.model_copy(
            update={
                "clone_url": clone_url,
                "default_branch": default_branch,
                "name": name,
            }
        )
