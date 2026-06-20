import hashlib
import math


class LocalHashEmbeddingProvider:
    def __init__(self, model: str, dimensions: int) -> None:
        self._model = model
        self._dimensions = dimensions

    @property
    def name(self) -> str:
        return "local"

    @property
    def model(self) -> str:
        return self._model

    @property
    def dimensions(self) -> int:
        return self._dimensions

    async def embed_batch(self, texts: list[str]) -> list[list[float]]:
        return [self._embed(text) for text in texts]

    async def close(self) -> None:
        return None

    def _embed(self, text: str) -> list[float]:
        vector = [0.0] * self._dimensions
        tokens = text.lower().split()

        for token in tokens or [text.lower()]:
            digest = hashlib.blake2b(
                f"{self._model}:{token}".encode("utf-8"),
                digest_size=16,
            ).digest()
            bucket = int.from_bytes(digest[:8], byteorder="big") % self._dimensions
            sign = 1.0 if digest[8] % 2 == 0 else -1.0
            vector[bucket] += sign

        magnitude = math.sqrt(sum(value * value for value in vector))
        if magnitude == 0:
            return vector
        return [value / magnitude for value in vector]
