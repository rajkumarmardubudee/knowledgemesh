import hashlib
from typing import Any

from knowledgemesh.ingestion.domain.models import DocumentFormat, IngestDocumentRequest, ParsedDocument


class DocumentMetadataExtractor:
    def extract(
        self,
        *,
        request: IngestDocumentRequest,
        parsed: ParsedDocument,
        content: bytes,
        document_format: DocumentFormat,
    ) -> dict[str, Any]:
        return {
            **request.metadata,
            **parsed.metadata,
            "filename": request.filename,
            "document_format": document_format.value,
            "content_sha256": hashlib.sha256(content).hexdigest(),
            "content_bytes": len(content),
            "parser_name": parsed.parser_name,
            "page_count": parsed.page_count,
            "author": parsed.author,
        }
