from typing import Protocol

from knowledgemesh.retrieval.domain.models import DocumentChunk, SearchRequest, SearchResponse


class DocumentChunkRepository(Protocol):
    async def create_index(self) -> None:
        """Create or update the backing search index."""

    async def index_chunk(self, chunk: DocumentChunk) -> None:
        """Index a document chunk."""

    async def bulk_index_chunks(self, chunks: list[DocumentChunk]) -> None:
        """Index multiple document chunks."""

    async def search(self, request: SearchRequest) -> SearchResponse:
        """Search document chunks."""
