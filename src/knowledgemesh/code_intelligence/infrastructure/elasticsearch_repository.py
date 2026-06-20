from typing import Any

from knowledgemesh.code_intelligence.domain.models import AnalyzedFile, RepositorySyncResult
from knowledgemesh.core.config import Settings
from knowledgemesh.retrieval.infrastructure.elasticsearch_client import ElasticsearchClient


class ElasticsearchCodeIntelligenceRepository:
    def __init__(self, client: ElasticsearchClient, settings: Settings) -> None:
        self._client = client
        self._settings = settings

    async def create_index(self) -> None:
        exists = await self._client.raw.indices.exists(index=self._settings.code_intelligence_index)
        if exists:
            return
        await self._client.raw.indices.create(
            index=self._settings.code_intelligence_index,
            **self._mapping(),
        )

    async def get_file_hashes(
        self,
        tenant_id: str,
        repository_id: str,
    ) -> dict[str, str]:
        query = {
            "size": 10000,
            "_source": ["path", "content_sha256"],
            "query": {
                "bool": {
                    "filter": [
                        {"term": {"entity_type": "file"}},
                        {"term": {"tenant_id": tenant_id}},
                        {"term": {"repository_id": repository_id}},
                    ]
                }
            },
        }
        response = await self._client.raw.search(
            index=self._settings.code_intelligence_index,
            **query,
        )
        return {
            hit["_source"]["path"]: hit["_source"]["content_sha256"]
            for hit in response["hits"]["hits"]
            if "path" in hit["_source"] and "content_sha256" in hit["_source"]
        }

    async def delete_paths(
        self,
        tenant_id: str,
        repository_id: str,
        paths: set[str],
    ) -> None:
        if not paths:
            return
        await self._client.raw.delete_by_query(
            index=self._settings.code_intelligence_index,
            refresh=True,
            conflicts="proceed",
            query={
                "bool": {
                    "filter": [
                        {"term": {"tenant_id": tenant_id}},
                        {"term": {"repository_id": repository_id}},
                        {"terms": {"path": sorted(paths)}},
                    ]
                }
            },
        )

    async def search_code(
        self,
        *,
        tenant_id: str,
        query: str,
        repository_ids: list[str],
        acl_subjects: list[str],
        size: int,
    ) -> list[dict[str, Any]]:
        filters: list[dict[str, Any]] = [{"term": {"tenant_id": tenant_id}}]
        if repository_ids:
            filters.append({"terms": {"repository_id": repository_ids}})
        if acl_subjects:
            filters.append({"terms": {"acl_subjects": acl_subjects}})

        response = await self._client.raw.search(
            index=self._settings.code_intelligence_index,
            size=size,
            query={
                "bool": {
                    "must": [
                        {
                            "multi_match": {
                                "query": query,
                                "fields": [
                                    "content^2",
                                    "name^3",
                                    "route^3",
                                    "path^2",
                                    "kind",
                                ],
                            }
                        }
                    ],
                    "filter": filters,
                }
            },
            _source=[
                "entity_type",
                "repository_id",
                "repository_name",
                "path",
                "language",
                "name",
                "kind",
                "route",
                "method",
                "content",
            ],
        )
        return [
            {
                **hit.get("_source", {}),
                "score": hit.get("_score"),
            }
            for hit in response["hits"]["hits"]
        ]

    async def index_analysis(
        self,
        analyzed_files: list[AnalyzedFile],
        result: RepositorySyncResult,
    ) -> None:
        if not analyzed_files:
            return

        try:
            from elasticsearch.helpers import async_bulk
        except ImportError as exc:
            raise RuntimeError("elasticsearch helpers are unavailable") from exc

        actions: list[dict[str, Any]] = []
        await self.delete_paths(
            tenant_id=result.tenant_id,
            repository_id=result.repository_id,
            paths={item.source_file.path for item in analyzed_files},
        )

        for analyzed in analyzed_files:
            source_file = analyzed.source_file
            file_id = self._id(
                "file",
                source_file.tenant_id,
                source_file.repository_id,
                source_file.path,
            )
            actions.append(
                {
                    "_op_type": "index",
                    "_index": self._settings.code_intelligence_index,
                    "_id": file_id,
                    "_source": {
                        "entity_type": "file",
                        **source_file.model_dump(mode="json"),
                        "content": source_file.content,
                        "sync": result.model_dump(mode="json"),
                    },
                }
            )

            for symbol in analyzed.symbols:
                actions.append(
                    {
                        "_op_type": "index",
                        "_index": self._settings.code_intelligence_index,
                        "_id": self._id(
                            "symbol",
                            source_file.tenant_id,
                            source_file.repository_id,
                            source_file.path,
                            symbol.name,
                            str(symbol.start_line),
                        ),
                        "_source": {
                            "entity_type": "symbol",
                            "tenant_id": source_file.tenant_id,
                            "repository_id": source_file.repository_id,
                            "repository_name": source_file.repository_name,
                            "branch": source_file.branch,
                            "commit_sha": source_file.commit_sha,
                            "path": source_file.path,
                            "acl_subjects": source_file.acl_subjects,
                            **symbol.model_dump(mode="json"),
                        },
                    }
                )

            for dependency in analyzed.dependencies:
                actions.append(
                    {
                        "_op_type": "index",
                        "_index": self._settings.code_intelligence_index,
                        "_id": self._id(
                            "dependency",
                            source_file.tenant_id,
                            source_file.repository_id,
                            source_file.path,
                            dependency.name,
                            str(dependency.line),
                        ),
                        "_source": {
                            "entity_type": "dependency",
                            "tenant_id": source_file.tenant_id,
                            "repository_id": source_file.repository_id,
                            "repository_name": source_file.repository_name,
                            "branch": source_file.branch,
                            "commit_sha": source_file.commit_sha,
                            "path": source_file.path,
                            "acl_subjects": source_file.acl_subjects,
                            **dependency.model_dump(mode="json"),
                        },
                    }
                )

            for mapping in analyzed.api_mappings:
                actions.append(
                    {
                        "_op_type": "index",
                        "_index": self._settings.code_intelligence_index,
                        "_id": self._id(
                            "api",
                            source_file.tenant_id,
                            source_file.repository_id,
                            source_file.path,
                            mapping.method,
                            mapping.route,
                        ),
                        "_source": {
                            "entity_type": "api_mapping",
                            "tenant_id": source_file.tenant_id,
                            "repository_id": source_file.repository_id,
                            "repository_name": source_file.repository_name,
                            "branch": source_file.branch,
                            "commit_sha": source_file.commit_sha,
                            "path": source_file.path,
                            "acl_subjects": source_file.acl_subjects,
                            **mapping.model_dump(mode="json"),
                        },
                    }
                )

        await async_bulk(self._client.raw, actions, refresh="wait_for")

    def _mapping(self) -> dict[str, Any]:
        return {
            "settings": {
                "number_of_shards": 1,
                "number_of_replicas": 0,
            },
            "mappings": {
                "dynamic": True,
                "properties": {
                    "entity_type": {"type": "keyword"},
                    "tenant_id": {"type": "keyword"},
                    "repository_id": {"type": "keyword"},
                    "repository_name": {"type": "keyword"},
                    "branch": {"type": "keyword"},
                    "commit_sha": {"type": "keyword"},
                    "path": {"type": "keyword"},
                    "language": {"type": "keyword"},
                    "content": {"type": "text"},
                    "content_sha256": {"type": "keyword"},
                    "name": {"type": "keyword"},
                    "kind": {"type": "keyword"},
                    "route": {"type": "keyword"},
                    "method": {"type": "keyword"},
                    "acl_subjects": {"type": "keyword"},
                    "start_line": {"type": "integer"},
                    "end_line": {"type": "integer"},
                    "line": {"type": "integer"},
                    "indexed_at": {"type": "date"},
                },
            },
        }

    def _id(self, *parts: str) -> str:
        return ":".join(part.replace(":", "_") for part in parts)
