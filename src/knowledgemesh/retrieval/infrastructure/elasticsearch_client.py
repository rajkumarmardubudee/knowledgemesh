from types import TracebackType
from typing import Any, Self

from knowledgemesh.core.config import Settings
from knowledgemesh.core.exceptions import ApiError


class ElasticsearchClient:
    def __init__(self, settings: Settings) -> None:
        self._settings = settings
        self._client: Any | None = None

    @property
    def raw(self) -> Any:
        if self._client is None:
            self._client = self._build_client()
        return self._client

    def _build_client(self) -> Any:
        try:
            from elasticsearch import AsyncElasticsearch
        except ImportError as exc:
            raise ApiError(
                code="elasticsearch_client_missing",
                message="The elasticsearch package is not installed.",
                status_code=500,
            ) from exc

        kwargs: dict[str, Any] = {
            "hosts": [self._settings.elasticsearch_url],
            "request_timeout": self._settings.elasticsearch_request_timeout_seconds,
            "verify_certs": self._settings.elasticsearch_verify_certs,
        }

        if self._settings.elasticsearch_api_key:
            kwargs["api_key"] = self._settings.elasticsearch_api_key
        elif self._settings.elasticsearch_username and self._settings.elasticsearch_password:
            kwargs["basic_auth"] = (
                self._settings.elasticsearch_username,
                self._settings.elasticsearch_password,
            )

        return AsyncElasticsearch(**kwargs)

    async def check(self) -> None:
        try:
            is_available = await self.raw.ping()
        except Exception as exc:
            raise ApiError(
                code="elasticsearch_unavailable",
                message="Elasticsearch is unavailable.",
                status_code=503,
            ) from exc

        if not is_available:
            raise ApiError(
                code="elasticsearch_unavailable",
                message="Elasticsearch ping failed.",
                status_code=503,
            )

    async def close(self) -> None:
        if self._client is not None:
            await self._client.close()
            self._client = None

    async def __aenter__(self) -> Self:
        _ = self.raw
        return self

    async def __aexit__(
        self,
        exc_type: type[BaseException] | None,
        exc: BaseException | None,
        traceback: TracebackType | None,
    ) -> None:
        await self.close()
