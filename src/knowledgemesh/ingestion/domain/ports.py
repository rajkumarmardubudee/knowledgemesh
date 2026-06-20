from typing import Protocol

from knowledgemesh.ingestion.domain.models import DocumentFormat, ParsedDocument, TextChunk
from knowledgemesh.retrieval.domain.models import DocumentChunk


class DocumentParser(Protocol):
    @property
    def supported_format(self) -> DocumentFormat:
        """Document format handled by this parser."""

    async def parse(self, content: bytes, filename: str) -> ParsedDocument:
        """Parse raw document bytes into normalized text."""


class TextChunker(Protocol):
    async def chunk(self, text: str, document_id: str) -> list[TextChunk]:
        """Split normalized text into chunks."""


class ChunkIndexer(Protocol):
    async def create_index(self) -> None:
        """Create the backing index if it does not exist."""

    async def bulk_index_chunks(self, chunks: list[DocumentChunk]) -> None:
        """Persist chunks into a search index."""
