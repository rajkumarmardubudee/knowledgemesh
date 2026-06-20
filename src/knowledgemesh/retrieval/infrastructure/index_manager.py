from typing import Any

from knowledgemesh.core.config import Settings
from knowledgemesh.retrieval.infrastructure.elasticsearch_client import ElasticsearchClient


class ElasticsearchIndexManager:
    def __init__(self, client: ElasticsearchClient, settings: Settings) -> None:
        self._client = client
        self._settings = settings

    @property
    def index_name(self) -> str:
        return self._settings.elasticsearch_document_chunks_index

    def document_chunk_mapping(self) -> dict[str, Any]:
        return {
            "settings": {
                "number_of_shards": 1,
                "number_of_replicas": 0,
                "analysis": {
                    "analyzer": {
                        "km_text_analyzer": {
                            "type": "standard",
                            "stopwords": "_english_",
                        }
                    }
                },
            },
            "mappings": {
                "dynamic": "strict",
                "properties": {
                    "tenant_id": {"type": "keyword"},
                    "source_id": {"type": "keyword"},
                    "document_id": {"type": "keyword"},
                    "chunk_id": {"type": "keyword"},
                    "content": {"type": "text", "analyzer": "km_text_analyzer"},
                    "content_vector": {
                        "type": "dense_vector",
                        "dims": self._settings.elasticsearch_vector_dimensions,
                        "index": True,
                        "similarity": "cosine",
                    },
                    "title": {
                        "type": "text",
                        "fields": {"keyword": {"type": "keyword", "ignore_above": 512}},
                    },
                    "source_type": {"type": "keyword"},
                    "acl_subjects": {"type": "keyword"},
                    "tags": {"type": "keyword"},
                    "classification": {"type": "keyword"},
                    "citation_url": {"type": "keyword", "ignore_above": 2048},
                    "metadata": {"type": "flattened"},
                    "created_at": {"type": "date"},
                    "updated_at": {"type": "date"},
                },
            },
        }

    async def create_document_chunks_index(self) -> None:
        exists = await self._client.raw.indices.exists(index=self.index_name)
        if exists:
            return

        await self._client.raw.indices.create(
            index=self.index_name,
            **self.document_chunk_mapping(),
        )

    async def delete_document_chunks_index(self) -> None:
        exists = await self._client.raw.indices.exists(index=self.index_name)
        if exists:
            await self._client.raw.indices.delete(index=self.index_name)
