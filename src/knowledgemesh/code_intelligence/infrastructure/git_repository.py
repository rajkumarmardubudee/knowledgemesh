import asyncio
import hashlib
from pathlib import Path

from knowledgemesh.code_intelligence.domain.models import RegisterRepositoryRequest
from knowledgemesh.core.config import Settings
from knowledgemesh.core.exceptions import ApiError


class GitRepositoryClient:
    def __init__(self, settings: Settings) -> None:
        self._settings = settings

    async def sync(self, request: RegisterRepositoryRequest) -> tuple[Path, str]:
        if request.local_path:
            repository_path = Path(request.local_path).resolve()
            if not repository_path.exists():
                raise ApiError(
                    code="local_repository_not_found",
                    message="Local repository path does not exist.",
                    status_code=404,
                    details={"local_path": str(repository_path)},
                )
            commit_sha = await self._current_commit(repository_path)
            return repository_path, commit_sha

        if not request.clone_url:
            raise ApiError(
                code="repository_clone_url_required",
                message="clone_url or local_path is required.",
                status_code=422,
            )

        workspace = Path(self._settings.code_intelligence_workspace_dir).resolve()
        workspace.mkdir(parents=True, exist_ok=True)
        repository_path = workspace / self._safe_repository_dir(request)

        if repository_path.exists():
            await self._run_git(["fetch", "--all", "--prune"], cwd=repository_path)
            await self._run_git(["checkout", request.default_branch], cwd=repository_path)
            await self._run_git(["pull", "--ff-only"], cwd=repository_path)
        else:
            await self._run_git(
                [
                    "clone",
                    "--branch",
                    request.default_branch,
                    "--single-branch",
                    request.clone_url,
                    str(repository_path),
                ],
                cwd=workspace,
            )

        commit_sha = await self._current_commit(repository_path)
        return repository_path, commit_sha

    async def changed_paths(
        self,
        repository_path: Path,
        previous_commit_sha: str | None,
        current_commit_sha: str,
    ) -> tuple[set[str] | None, set[str]]:
        if not previous_commit_sha or previous_commit_sha == current_commit_sha:
            return (set() if previous_commit_sha == current_commit_sha else None), set()

        previous_exists = await self._try_run_git(
            ["cat-file", "-e", f"{previous_commit_sha}^{{commit}}"],
            cwd=repository_path,
        )
        if previous_exists is None:
            return None, set()

        output = await self._try_run_git(
            ["diff", "--name-status", previous_commit_sha, current_commit_sha],
            cwd=repository_path,
        )
        if output is None:
            return None, set()

        changed: set[str] = set()
        deleted: set[str] = set()
        for line in output.splitlines():
            parts = line.split("\t")
            if len(parts) < 2:
                continue
            status = parts[0][0]
            if status == "D":
                deleted.add(parts[1])
            elif status == "R" and len(parts) >= 3:
                deleted.add(parts[1])
                changed.add(parts[2])
            elif status in {"A", "C", "M", "T"}:
                changed.add(parts[1])
        return changed, deleted

    async def _current_commit(self, repository_path: Path) -> str:
        return await self._run_git(["rev-parse", "HEAD"], cwd=repository_path)

    async def _run_git(self, args: list[str], cwd: Path) -> str:
        command = [self._settings.git_command, *args]
        try:
            process = await asyncio.create_subprocess_exec(
                *command,
                cwd=str(cwd),
                stdout=asyncio.subprocess.PIPE,
                stderr=asyncio.subprocess.PIPE,
            )
        except FileNotFoundError as exc:
            raise ApiError(
                code="git_command_not_found",
                message="Git command was not found.",
                status_code=500,
                details={"git_command": self._settings.git_command},
            ) from exc

        stdout, stderr = await process.communicate()
        if process.returncode != 0:
            raise ApiError(
                code="git_command_failed",
                message="Git command failed.",
                status_code=502,
                details={
                    "command": " ".join(command),
                    "stderr": stderr.decode("utf-8", errors="replace")[-2000:],
                },
            )
        return stdout.decode("utf-8", errors="replace").strip()

    async def _try_run_git(self, args: list[str], cwd: Path) -> str | None:
        command = [self._settings.git_command, *args]
        try:
            process = await asyncio.create_subprocess_exec(
                *command,
                cwd=str(cwd),
                stdout=asyncio.subprocess.PIPE,
                stderr=asyncio.subprocess.PIPE,
            )
        except FileNotFoundError as exc:
            raise ApiError(
                code="git_command_not_found",
                message="Git command was not found.",
                status_code=500,
                details={"git_command": self._settings.git_command},
            ) from exc

        stdout, _stderr = await process.communicate()
        if process.returncode != 0:
            return None
        return stdout.decode("utf-8", errors="replace").strip()

    def _safe_repository_dir(self, request: RegisterRepositoryRequest) -> str:
        digest = hashlib.sha256(
            f"{request.tenant_id}:{request.repository_id}:{request.name}".encode("utf-8")
        ).hexdigest()[:12]
        return f"{request.repository_id}-{digest}".replace("/", "-").replace("\\", "-")
