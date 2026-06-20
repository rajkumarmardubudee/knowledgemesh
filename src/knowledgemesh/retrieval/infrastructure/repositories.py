from typing import Any

from knowledgemesh.core.config import Settings
from knowledgemesh.retrieval.domain.models import (
    DocumentChunk,
    SearchHit,
    SearchRequest,
    SearchResponse,
)
from knowledgemesh.retrieval.infrastructure.elasticsearch_client import ElasticsearchClient
from knowledgemesh.retrieval.infrastructure.index_manager import ElasticsearchIndexManager
from knowledgemesh.retrieval.infrastructure.query_builder import ElasticsearchQueryBuilder


class ElasticsearchDocumentChunkRepository:
    def __init__(self, client: ElasticsearchClient, settings: Settings) -> None:
        self._client = client
        self._settings = settings
        self._index_manager = ElasticsearchIndexManager(client=client, settings=settings)
        self._query_builder = ElasticsearchQueryBuilder(settings=settings)

    async def create_index(self) -> None:
        await self._index_manager.create_document_chunks_index()

    async def index_chunk(self, chunk: DocumentChunk) -> None:
        await self._client.raw.index(
            index=self._settings.elasticsearch_document_chunks_index,
            id=self._document_id(chunk),
            document=self._serialize_chunk(chunk),
            refresh="wait_for",
        )

    async def bulk_index_chunks(self, chunks: list[DocumentChunk]) -> None:
        if not chunks:
            return

        try:
            from elasticsearch.helpers import async_bulk
        except ImportError as exc:
            raise RuntimeError("elasticsearch helpers are unavailable") from exc

        actions = [
            {
                "_op_type": "index",
                "_index": self._settings.elasticsearch_document_chunks_index,
                "_id": self._document_id(chunk),
                "_source": self._serialize_chunk(chunk),
            }
            for chunk in chunks
        ]
        await async_bulk(self._client.raw, actions, refresh="wait_for")

    async def search(self, request: SearchRequest) -> SearchResponse:
        query = self._query_builder.build(request)
        response = await self._client.raw.search(
            index=self._settings.elasticsearch_document_chunks_index,
            **query,
        )

        hits = [self._to_search_hit(hit) for hit in response["hits"]["hits"]]
        total = response["hits"]["total"]
        total_value = total["value"] if isinstance(total, dict) else int(total)

        return SearchResponse(
            mode=request.mode,
            took_ms=response.get("took"),
            total=total_value,
            hits=hits,
        )

    def _document_id(self, chunk: DocumentChunk) -> str:
        return f"{chunk.tenant_id}:{chunk.document_id}:{chunk.chunk_id}"

    def _serialize_chunk(self, chunk: DocumentChunk) -> dict[str, Any]:
        return chunk.model_dump(mode="json")

    def _to_search_hit(self, hit: dict[str, Any]) -> SearchHit:
        source = hit["_source"]
        return SearchHit(
            tenant_id=source["tenant_id"],
            document_id=source["document_id"],
            chunk_id=source["chunk_id"],
            content=source["content"],
            score=float(hit["_score"] or 0.0),
            title=source.get("title"),
            source_id=source.get("source_id"),
            source_type=source.get("source_type"),
            tags=source.get("tags", []),
            classification=source.get("classification"),
            citation_url=source.get("citation_url"),
            metadata=source.get("metadata", {}),
        )
