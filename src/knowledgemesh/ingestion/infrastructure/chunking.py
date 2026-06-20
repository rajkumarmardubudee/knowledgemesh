import hashlib

from knowledgemesh.ingestion.domain.models import TextChunk


class RecursiveTextChunker:
    def __init__(self, *, chunk_size: int, chunk_overlap: int) -> None:
        self._chunk_size = max(1, chunk_size)
        self._chunk_overlap = max(0, min(chunk_overlap, self._chunk_size - 1))

    async def chunk(self, text: str, document_id: str) -> list[TextChunk]:
        normalized = self._normalize_text(text)
        if not normalized:
            return []

        chunks: list[TextChunk] = []
        start = 0
        ordinal = 0

        while start < len(normalized):
            target_end = min(start + self._chunk_size, len(normalized))
            end = self._find_boundary(normalized, start, target_end)
            content = normalized[start:end].strip()

            if content:
                chunks.append(
                    TextChunk(
                        chunk_id=self._chunk_id(document_id, ordinal, content),
                        content=content,
                        start_offset=start,
                        end_offset=end,
                        ordinal=ordinal,
                    )
                )
                ordinal += 1

            if end >= len(normalized):
                break
            start = max(0, end - self._chunk_overlap)

        return chunks

    def _normalize_text(self, text: str) -> str:
        lines = [line.rstrip() for line in text.replace("\r\n", "\n").replace("\r", "\n").split("\n")]
        return "\n".join(lines).strip()

    def _find_boundary(self, text: str, start: int, target_end: int) -> int:
        if target_end >= len(text):
            return len(text)

        for separator in ("\n\n", "\n", ". ", " "):
            boundary = text.rfind(separator, start, target_end)
            if boundary > start:
                return boundary + len(separator)

        return target_end

    def _chunk_id(self, document_id: str, ordinal: int, content: str) -> str:
        digest = hashlib.sha256(f"{document_id}:{ordinal}:{content}".encode("utf-8")).hexdigest()
        return digest[:32]
