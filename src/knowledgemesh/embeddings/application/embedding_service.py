import asyncio
import hashlib
import logging
import math

from knowledgemesh.core.config import Settings
from knowledgemesh.core.exceptions import ApiError
from knowledgemesh.embeddings.application.cache import EmbeddingCache
from knowledgemesh.embeddings.domain.models import (
    EmbeddingRequest,
    EmbeddingResponse,
    EmbeddingVector,
)
from knowledgemesh.embeddings.domain.ports import EmbeddingProvider


class EmbeddingService:
    def __init__(self, provider: EmbeddingProvider, settings: Settings) -> None:
        self._provider = provider
        self._settings = settings
        self._cache = EmbeddingCache(
            max_entries=settings.embedding_cache_max_entries,
            ttl_seconds=settings.embedding_cache_ttl_seconds,
        )
        self._logger = logging.getLogger("knowledgemesh.embeddings")

    async def embed(self, request: EmbeddingRequest) -> EmbeddingResponse:
        model = request.model or self._provider.model
        dimensions = request.dimensions or self._provider.dimensions

        if model != self._provider.model:
            raise ApiError(
                code="embedding_model_mismatch",
                message="The selected provider was configured for a different embedding model.",
                status_code=422,
                details={"configured_model": self._provider.model, "requested_model": model},
            )

        if dimensions != self._provider.dimensions:
            raise ApiError(
                code="embedding_dimensions_mismatch",
                message="The selected provider was configured for different embedding dimensions.",
                status_code=422,
                details={
                    "configured_dimensions": self._provider.dimensions,
                    "requested_dimensions": dimensions,
                },
            )

        output: list[EmbeddingVector | None] = [None] * len(request.texts)
        misses: list[tuple[int, str, str]] = []

        for index, text in enumerate(request.texts):
            cache_key = self._cache_key(text=text, model=model, dimensions=dimensions)
            cached = self._cache.get(cache_key)
            if cached is not None:
                output[index] = EmbeddingVector(
                    index=index,
                    text=text,
                    vector=cached,
                    cached=True,
                )
            else:
                misses.append((index, text, cache_key))

        for batch in self._batches(misses, self._settings.embedding_batch_size):
            vectors = await self._embed_with_retries([text for _, text, _ in batch])
            if len(vectors) != len(batch):
                raise ApiError(
                    code="embedding_provider_invalid_response",
                    message="Embedding provider returned a different number of vectors than requested.",
                    status_code=502,
                    details={"expected": len(batch), "actual": len(vectors)},
                )

            for (index, text, cache_key), vector in zip(batch, vectors, strict=True):
                normalized = self._normalize(vector) if request.normalize else vector
                self._validate_vector(normalized, dimensions)
                self._cache.set(cache_key, normalized)
                output[index] = EmbeddingVector(
                    index=index,
                    text=text,
                    vector=normalized,
                    cached=False,
                )

        return EmbeddingResponse(
            provider=self._provider.name,
            model=model,
            dimensions=dimensions,
            embeddings=[item for item in output if item is not None],
        )

    async def close(self) -> None:
        await self._provider.close()

    async def _embed_with_retries(self, texts: list[str]) -> list[list[float]]:
        attempts = max(1, self._settings.embedding_retry_attempts)
        base_delay = self._settings.embedding_retry_base_delay_seconds
        last_error: Exception | None = None

        for attempt in range(1, attempts + 1):
            try:
                return await self._provider.embed_batch(texts)
            except Exception as exc:
                last_error = exc
                if attempt == attempts:
                    break

                delay = base_delay * (2 ** (attempt - 1))
                self._logger.warning(
                    "Embedding provider call failed; retrying",
                    extra={
                        "event": "embedding_retry",
                        "provider": self._provider.name,
                        "attempt": attempt,
                        "delay_seconds": delay,
                    },
                )
                await asyncio.sleep(delay)

        raise ApiError(
            code="embedding_provider_failed",
            message="Embedding provider failed after retries.",
            status_code=502,
        ) from last_error

    def _cache_key(self, *, text: str, model: str, dimensions: int) -> str:
        payload = f"{self._provider.name}\x1f{model}\x1f{dimensions}\x1f{text}".encode("utf-8")
        return hashlib.sha256(payload).hexdigest()

    def _batches(
        self,
        items: list[tuple[int, str, str]],
        batch_size: int,
    ) -> list[list[tuple[int, str, str]]]:
        effective_size = max(1, batch_size)
        return [items[index : index + effective_size] for index in range(0, len(items), effective_size)]

    def _validate_vector(self, vector: list[float], dimensions: int) -> None:
        if len(vector) != dimensions:
            raise ApiError(
                code="embedding_provider_invalid_dimensions",
                message="Embedding provider returned a vector with invalid dimensions.",
                status_code=502,
                details={"expected": dimensions, "actual": len(vector)},
            )

    def _normalize(self, vector: list[float]) -> list[float]:
        magnitude = math.sqrt(sum(value * value for value in vector))
        if magnitude == 0:
            return vector
        return [value / magnitude for value in vector]
