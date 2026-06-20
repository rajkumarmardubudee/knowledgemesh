from typing import Any
from urllib.parse import quote

import httpx

from knowledgemesh.core.config import Settings
from knowledgemesh.core.exceptions import ApiError


class GitLabClient:
    def __init__(self, settings: Settings) -> None:
        self._settings = settings
        self._client = httpx.AsyncClient(timeout=settings.embedding_request_timeout_seconds)

    async def get_project(self, project_id: str) -> dict[str, Any]:
        if not self._settings.gitlab_base_url or not self._settings.gitlab_token:
            raise ApiError(
                code="gitlab_configuration_required",
                message="KM_GITLAB_BASE_URL and KM_GITLAB_TOKEN are required.",
                status_code=500,
            )

        encoded = quote(project_id, safe="")
        response = await self._client.get(
            f"{self._settings.gitlab_base_url.rstrip('/')}/api/v4/projects/{encoded}",
            headers={"PRIVATE-TOKEN": self._settings.gitlab_token},
        )
        try:
            response.raise_for_status()
        except httpx.HTTPStatusError as exc:
            raise ApiError(
                code="gitlab_project_fetch_failed",
                message="Failed to fetch GitLab project.",
                status_code=502,
                details={"status_code": response.status_code, "body": response.text[:500]},
            ) from exc
        return response.json()

    async def close(self) -> None:
        await self._client.aclose()
