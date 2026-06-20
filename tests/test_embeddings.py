import asyncio
from dataclasses import dataclass, field

from knowledgemesh.core.config import Settings
from knowledgemesh.embeddings.application.embedding_service import EmbeddingService
from knowledgemesh.embeddings.domain.models import EmbeddingRequest
from knowledgemesh.embeddings.infrastructure.local_provider import LocalHashEmbeddingProvider


def test_local_embedding_provider_returns_deterministic_vectors() -> None:
    asyncio.run(_test_local_embedding_provider_returns_deterministic_vectors())


async def _test_local_embedding_provider_returns_deterministic_vectors() -> None:
    provider = LocalHashEmbeddingProvider(model="local-test", dimensions=8)

    first = await provider.embed_batch(["incident response"])
    second = await provider.embed_batch(["incident response"])

    assert first == second
    assert len(first[0]) == 8


def test_embedding_service_caches_repeated_texts() -> None:
    asyncio.run(_test_embedding_service_caches_repeated_texts())


async def _test_embedding_service_caches_repeated_texts() -> None:
    provider = CountingProvider(dimensions=4)
    service = EmbeddingService(
        provider=provider,
        settings=Settings(
            embedding_dimensions=4,
            embedding_batch_size=2,
            embedding_cache_max_entries=100,
        ),
    )

    first = await service.embed(EmbeddingRequest(texts=["alpha"]))
    second = await service.embed(EmbeddingRequest(texts=["alpha"]))

    assert provider.calls == 1
    assert first.embeddings[0].cached is False
    assert second.embeddings[0].cached is True


def test_embedding_service_batches_cache_misses() -> None:
    asyncio.run(_test_embedding_service_batches_cache_misses())


async def _test_embedding_service_batches_cache_misses() -> None:
    provider = CountingProvider(dimensions=4)
    service = EmbeddingService(
        provider=provider,
        settings=Settings(embedding_dimensions=4, embedding_batch_size=2),
    )

    await service.embed(EmbeddingRequest(texts=["a", "b", "c"]))

    assert provider.calls == 2
    assert provider.batch_sizes == [2, 1]


def test_embedding_service_retries_transient_failures() -> None:
    asyncio.run(_test_embedding_service_retries_transient_failures())


async def _test_embedding_service_retries_transient_failures() -> None:
    provider = FailingOnceProvider(dimensions=4)
    service = EmbeddingService(
        provider=provider,
        settings=Settings(
            embedding_dimensions=4,
            embedding_retry_attempts=2,
            embedding_retry_base_delay_seconds=0,
        ),
    )

    response = await service.embed(EmbeddingRequest(texts=["alpha"]))

    assert provider.calls == 2
    assert len(response.embeddings) == 1


@dataclass
class CountingProvider:
    dimensions: int
    calls: int = 0
    batch_sizes: list[int] = field(default_factory=list)

    @property
    def name(self) -> str:
        return "counting"

    @property
    def model(self) -> str:
        return "counting-model"

    async def embed_batch(self, texts: list[str]) -> list[list[float]]:
        self.calls += 1
        self.batch_sizes.append(len(texts))
        return [[1.0, 0.0, 0.0, 0.0] for _ in texts]

    async def close(self) -> None:
        return None


class FailingOnceProvider(CountingProvider):
    async def embed_batch(self, texts: list[str]) -> list[list[float]]:
        self.calls += 1
        if self.calls == 1:
            raise RuntimeError("transient failure")
        return [[1.0, 0.0, 0.0, 0.0] for _ in texts]
