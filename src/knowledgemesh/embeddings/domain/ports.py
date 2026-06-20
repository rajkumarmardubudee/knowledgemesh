from typing import Protocol


class EmbeddingProvider(Protocol):
    @property
    def name(self) -> str:
        """Provider name."""

    @property
    def model(self) -> str:
        """Provider model identifier."""

    @property
    def dimensions(self) -> int:
        """Embedding vector dimensions."""

    async def embed_batch(self, texts: list[str]) -> list[list[float]]:
        """Embed one batch of texts."""

    async def close(self) -> None:
        """Release provider resources."""
