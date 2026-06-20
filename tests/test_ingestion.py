import asyncio
import base64
from dataclasses import dataclass, field

from knowledgemesh.core.config import Settings
from knowledgemesh.embeddings.application.embedding_service import EmbeddingService
from knowledgemesh.embeddings.infrastructure.local_provider import LocalHashEmbeddingProvider
from knowledgemesh.ingestion.application.ingestion_service import IngestionService
from knowledgemesh.ingestion.domain.models import DocumentFormat, IngestDocumentRequest
from knowledgemesh.ingestion.infrastructure.chunking import RecursiveTextChunker
from knowledgemesh.ingestion.infrastructure.metadata import DocumentMetadataExtractor
from knowledgemesh.ingestion.infrastructure.parsers import MarkdownParser, ParserRegistry, TxtParser
from knowledgemesh.retrieval.domain.models import DocumentChunk


def test_txt_parser_extracts_text() -> None:
    asyncio.run(_test_txt_parser_extracts_text())


async def _test_txt_parser_extracts_text() -> None:
    parsed = await TxtParser().parse(b"hello knowledge mesh", "note.txt")

    assert parsed.text == "hello knowledge mesh"
    assert parsed.title == "note"


def test_markdown_parser_extracts_title_and_text() -> None:
    asyncio.run(_test_markdown_parser_extracts_title_and_text())


async def _test_markdown_parser_extracts_title_and_text() -> None:
    parsed = await MarkdownParser().parse(b"# Runbook\n\nUse `kubectl get pods`.", "runbook.md")

    assert parsed.title == "Runbook"
    assert "kubectl get pods" in parsed.text


def test_chunker_creates_overlapping_chunks() -> None:
    asyncio.run(_test_chunker_creates_overlapping_chunks())


async def _test_chunker_creates_overlapping_chunks() -> None:
    chunker = RecursiveTextChunker(chunk_size=20, chunk_overlap=5)

    chunks = await chunker.chunk("alpha beta gamma delta epsilon zeta", "doc-1")

    assert len(chunks) > 1
    assert chunks[0].ordinal == 0
    assert chunks[1].start_offset < chunks[0].end_offset


def test_ingestion_service_embeds_and_indexes_txt_document() -> None:
    asyncio.run(_test_ingestion_service_embeds_and_indexes_txt_document())


async def _test_ingestion_service_embeds_and_indexes_txt_document() -> None:
    settings = Settings(
        embedding_dimensions=8,
        ingestion_chunk_size=40,
        ingestion_chunk_overlap=5,
        ingestion_retry_base_delay_seconds=0,
    )
    indexer = FakeChunkIndexer()
    embedding_service = EmbeddingService(
        provider=LocalHashEmbeddingProvider(model=settings.embedding_model, dimensions=8),
        settings=settings,
    )
    service = IngestionService(
        settings=settings,
        parser_registry=ParserRegistry(),
        metadata_extractor=DocumentMetadataExtractor(),
        chunker=RecursiveTextChunker(chunk_size=40, chunk_overlap=5),
        embedding_service=embedding_service,
        chunk_repository=indexer,
    )
    content = b"Incident runbook. Restart service. Verify dashboards. Notify owner."

    result = await service.ingest_document(
        IngestDocumentRequest(
            tenant_id="tenant-a",
            filename="runbook.txt",
            format=DocumentFormat.TXT,
            content_base64=base64.b64encode(content).decode("ascii"),
            acl_subjects=["group:sre"],
            tags=["incident"],
        )
    )

    assert result.status == "completed"
    assert result.chunks_indexed == len(indexer.chunks)
    assert indexer.chunks[0].tenant_id == "tenant-a"
    assert indexer.chunks[0].content_vector is not None
    assert len(indexer.chunks[0].content_vector) == 8
    assert indexer.chunks[0].metadata["document_format"] == "txt"


@dataclass
class FakeChunkIndexer:
    chunks: list[DocumentChunk] = field(default_factory=list)
    index_created: bool = False

    async def create_index(self) -> None:
        self.index_created = True

    async def bulk_index_chunks(self, chunks: list[DocumentChunk]) -> None:
        self.chunks.extend(chunks)
