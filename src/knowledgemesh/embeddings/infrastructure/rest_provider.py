from typing import Any

import httpx

from knowledgemesh.core.exceptions import ApiError


class InternalRestEmbeddingProvider:
    def __init__(
        self,
        *,
        url: str,
        api_key: str | None,
        model: str,
        dimensions: int,
        timeout_seconds: float,
    ) -> None:
        self._url = url
        self._api_key = api_key
        self._model = model
        self._dimensions = dimensions
        self._client = httpx.AsyncClient(timeout=timeout_seconds)

    @property
    def name(self) -> str:
        return "internal"

    @property
    def model(self) -> str:
        return self._model

    @property
    def dimensions(self) -> int:
        return self._dimensions

    async def embed_batch(self, texts: list[str]) -> list[list[float]]:
        headers = {}
        if self._api_key:
            headers["authorization"] = f"Bearer {self._api_key}"

        response = await self._client.post(
            self._url,
            headers=headers,
            json={
                "texts": texts,
                "model": self._model,
                "dimensions": self._dimensions,
            },
        )
        return self._parse_response(response)

    async def close(self) -> None:
        await self._client.aclose()

    def _parse_response(self, response: httpx.Response) -> list[list[float]]:
        try:
            response.raise_for_status()
        except httpx.HTTPStatusError as exc:
            raise ApiError(
                code="internal_embedding_http_error",
                message="Internal embedding API returned an error.",
                status_code=502,
                details={"status_code": response.status_code, "body": response.text[:500]},
            ) from exc

        payload = response.json()
        return _extract_vectors(payload)


class OpenAICompatibleEmbeddingProvider:
    def __init__(
        self,
        *,
        base_url: str,
        api_key: str,
        model: str,
        dimensions: int,
        timeout_seconds: float,
    ) -> None:
        self._base_url = base_url.rstrip("/")
        self._api_key = api_key
        self._model = model
        self._dimensions = dimensions
        self._client = httpx.AsyncClient(timeout=timeout_seconds)

    @property
    def name(self) -> str:
        return "openai_compatible"

    @property
    def model(self) -> str:
        return self._model

    @property
    def dimensions(self) -> int:
        return self._dimensions

    async def embed_batch(self, texts: list[str]) -> list[list[float]]:
        response = await self._client.post(
            f"{self._base_url}/embeddings",
            headers={"authorization": f"Bearer {self._api_key}"},
            json={
                "input": texts,
                "model": self._model,
                "dimensions": self._dimensions,
            },
        )
        return self._parse_response(response)

    async def close(self) -> None:
        await self._client.aclose()

    def _parse_response(self, response: httpx.Response) -> list[list[float]]:
        try:
            response.raise_for_status()
        except httpx.HTTPStatusError as exc:
            raise ApiError(
                code="openai_compatible_embedding_http_error",
                message="OpenAI-compatible embedding API returned an error.",
                status_code=502,
                details={"status_code": response.status_code, "body": response.text[:500]},
            ) from exc

        payload = response.json()
        return _extract_vectors(payload)


def _extract_vectors(payload: dict[str, Any]) -> list[list[float]]:
    if "embeddings" in payload:
        return [list(map(float, vector)) for vector in payload["embeddings"]]

    if "data" in payload:
        ordered = sorted(payload["data"], key=lambda item: item.get("index", 0))
        return [list(map(float, item["embedding"])) for item in ordered]

    raise ApiError(
        code="embedding_provider_invalid_payload",
        message="Embedding provider response did not contain embeddings.",
        status_code=502,
    )
