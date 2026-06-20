import asyncio
import base64
import hashlib
import logging
from datetime import UTC, datetime

from knowledgemesh.core.config import Settings
from knowledgemesh.core.exceptions import ApiError
from knowledgemesh.embeddings.application.embedding_service import EmbeddingService
from knowledgemesh.embeddings.domain.models import EmbeddingRequest
from knowledgemesh.ingestion.domain.models import (
    DocumentFormat,
    IngestDocumentRequest,
    IngestionResult,
    IngestionStatus,
    ParsedDocument,
)
from knowledgemesh.ingestion.domain.ports import ChunkIndexer, TextChunker
from knowledgemesh.ingestion.infrastructure.metadata import DocumentMetadataExtractor
from knowledgemesh.ingestion.infrastructure.parsers import ParserRegistry
from knowledgemesh.retrieval.domain.models import DocumentChunk


class IngestionService:
    def __init__(
        self,
        *,
        settings: Settings,
        parser_registry: ParserRegistry,
        metadata_extractor: DocumentMetadataExtractor,
        chunker: TextChunker,
        embedding_service: EmbeddingService,
        chunk_repository: ChunkIndexer,
    ) -> None:
        self._settings = settings
        self._parser_registry = parser_registry
        self._metadata_extractor = metadata_extractor
        self._chunker = chunker
        self._embedding_service = embedding_service
        self._chunk_repository = chunk_repository
        self._logger = logging.getLogger("knowledgemesh.ingestion")

    async def ingest_document(self, request: IngestDocumentRequest) -> IngestionResult:
        started_at = datetime.now(tz=UTC)
        content = self._decode_content(request.content_base64)
        document_format = request.format or self._detect_format(request.filename)
        document_id = request.document_id or self._document_id(
            tenant_id=request.tenant_id,
            filename=request.filename,
            content=content,
        )

        self._logger.info(
            "Starting document ingestion",
            extra={
                "event": "ingestion_started",
                "tenant_id": request.tenant_id,
                "document_id": document_id,
                "document_filename": request.filename,
                "format": document_format.value,
            },
        )

        parsed = await self._with_retries(
            "parse_document",
            lambda: self._parse_document(
                document_format=document_format,
                content=content,
                filename=request.filename,
            ),
        )
        chunks = await self._chunker.chunk(parsed.text, document_id=document_id)

        embeddings = await self._with_retries(
            "embed_chunks",
            lambda: self._embedding_service.embed(
                EmbeddingRequest(texts=[chunk.content for chunk in chunks])
            ),
        )

        metadata = self._metadata_extractor.extract(
            request=request,
            parsed=parsed,
            content=content,
            document_format=document_format,
        )

        indexed_chunks = [
            DocumentChunk(
                tenant_id=request.tenant_id,
                document_id=document_id,
                chunk_id=chunk.chunk_id,
                content=chunk.content,
                content_vector=embeddings.embeddings[index].vector,
                title=parsed.title or request.filename,
                source_id=request.source_id,
                source_type=request.source_type,
                acl_subjects=request.acl_subjects,
                tags=request.tags,
                classification=request.classification,
                citation_url=request.citation_url,
                metadata={
                    **metadata,
                    "chunk_ordinal": chunk.ordinal,
                    "chunk_start_offset": chunk.start_offset,
                    "chunk_end_offset": chunk.end_offset,
                },
            )
            for index, chunk in enumerate(chunks)
        ]

        await self._with_retries(
            "ensure_index",
            lambda: self._chunk_repository.create_index(),
        )

        await self._with_retries(
            "index_chunks",
            lambda: self._chunk_repository.bulk_index_chunks(indexed_chunks),
        )

        result = IngestionResult(
            status=IngestionStatus.COMPLETED,
            tenant_id=request.tenant_id,
            document_id=document_id,
            filename=request.filename,
            format=document_format,
            chunks_indexed=len(indexed_chunks),
            metadata=metadata,
            started_at=started_at,
        )

        self._logger.info(
            "Completed document ingestion",
            extra={
                "event": "ingestion_completed",
                "tenant_id": request.tenant_id,
                "document_id": document_id,
                "chunks_indexed": len(indexed_chunks),
            },
        )
        return result

    async def _parse_document(
        self,
        *,
        document_format: DocumentFormat,
        content: bytes,
        filename: str,
    ) -> ParsedDocument:
        parser = self._parser_registry.get(document_format)
        return await parser.parse(content=content, filename=filename)

    async def _with_retries(self, operation: str, call):
        attempts = max(1, self._settings.ingestion_retry_attempts)
        last_error: Exception | None = None

        for attempt in range(1, attempts + 1):
            try:
                return await call()
            except Exception as exc:
                last_error = exc
                if attempt == attempts:
                    break
                delay = self._settings.ingestion_retry_base_delay_seconds * (2 ** (attempt - 1))
                self._logger.warning(
                    "Ingestion operation failed; retrying",
                    extra={
                        "event": "ingestion_retry",
                        "operation": operation,
                        "attempt": attempt,
                        "delay_seconds": delay,
                    },
                )
                await asyncio.sleep(delay)

        raise ApiError(
            code="ingestion_operation_failed",
            message=f"Ingestion operation failed: {operation}.",
            status_code=502,
        ) from last_error

    def _decode_content(self, content_base64: str) -> bytes:
        try:
            content = base64.b64decode(content_base64, validate=True)
        except ValueError as exc:
            raise ApiError(
                code="invalid_document_content",
                message="content_base64 must be valid base64.",
                status_code=422,
            ) from exc

        if len(content) > self._settings.ingestion_max_document_bytes:
            raise ApiError(
                code="document_too_large",
                message="Document exceeds configured maximum size.",
                status_code=413,
                details={
                    "max_bytes": self._settings.ingestion_max_document_bytes,
                    "actual_bytes": len(content),
                },
            )
        return content

    def _detect_format(self, filename: str) -> DocumentFormat:
        suffix = filename.lower().rsplit(".", maxsplit=1)[-1]
        mapping = {
            "pdf": DocumentFormat.PDF,
            "docx": DocumentFormat.DOCX,
            "txt": DocumentFormat.TXT,
            "md": DocumentFormat.MARKDOWN,
            "markdown": DocumentFormat.MARKDOWN,
        }
        try:
            return mapping[suffix]
        except KeyError as exc:
            raise ApiError(
                code="unsupported_document_format",
                message="Unsupported document format.",
                status_code=422,
                details={"filename": filename},
            ) from exc

    def _document_id(self, *, tenant_id: str, filename: str, content: bytes) -> str:
        digest = hashlib.sha256(tenant_id.encode("utf-8") + b"\0" + filename.encode("utf-8") + b"\0" + content)
        return digest.hexdigest()
