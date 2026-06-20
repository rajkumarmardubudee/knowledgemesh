from typing import Any

import httpx

from knowledgemesh.core.config import Settings
from knowledgemesh.core.exceptions import ApiError


class OidcMetadataClient:
    def __init__(self, settings: Settings) -> None:
        self._settings = settings
        self._client = httpx.AsyncClient(timeout=settings.embedding_request_timeout_seconds)
        self._metadata: dict[str, Any] | None = None
        self._jwks: dict[str, Any] | None = None

    async def metadata(self) -> dict[str, Any]:
        if self._metadata is not None:
            return self._metadata
        if not self._settings.auth_oidc_discovery_url:
            raise ApiError(
                code="oidc_discovery_url_required",
                message="OIDC discovery URL is not configured.",
                status_code=500,
            )

        response = await self._client.get(self._settings.auth_oidc_discovery_url)
        try:
            response.raise_for_status()
        except httpx.HTTPStatusError as exc:
            raise ApiError(
                code="oidc_discovery_failed",
                message="Failed to fetch OIDC discovery metadata.",
                status_code=502,
                details={"status_code": response.status_code},
            ) from exc

        self._metadata = response.json()
        return self._metadata

    async def jwks(self) -> dict[str, Any]:
        if self._jwks is not None:
            return self._jwks

        jwks_url = self._settings.auth_jwks_url
        if not jwks_url:
            metadata = await self.metadata()
            jwks_url = metadata.get("jwks_uri")

        if not jwks_url:
            raise ApiError(
                code="jwks_url_required",
                message="JWKS URL is not configured and discovery metadata did not include one.",
                status_code=500,
            )

        response = await self._client.get(jwks_url)
        try:
            response.raise_for_status()
        except httpx.HTTPStatusError as exc:
            raise ApiError(
                code="jwks_fetch_failed",
                message="Failed to fetch JWKS.",
                status_code=502,
                details={"status_code": response.status_code},
            ) from exc

        self._jwks = response.json()
        return self._jwks

    async def close(self) -> None:
        await self._client.aclose()
