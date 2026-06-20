from typing import Any

from knowledgemesh.core.config import Settings
from knowledgemesh.retrieval.domain.models import MetadataFilter, SearchMode, SearchRequest


class ElasticsearchQueryBuilder:
    def __init__(self, settings: Settings) -> None:
        self._settings = settings

    def build(self, request: SearchRequest) -> dict[str, Any]:
        if request.mode == SearchMode.BM25:
            return self._build_bm25(request)
        if request.mode == SearchMode.VECTOR:
            return self._build_vector(request)
        return self._build_hybrid(request)

    def _build_bm25(self, request: SearchRequest) -> dict[str, Any]:
        return {
            "size": request.size,
            "query": {
                "bool": {
                    "must": [self._text_query(request.query, request.bm25_boost)],
                    "filter": self._filters(request.filters),
                }
            },
        }

    def _build_vector(self, request: SearchRequest) -> dict[str, Any]:
        return {
            "size": request.size,
            "knn": {
                "field": "content_vector",
                "query_vector": request.query_vector,
                "k": request.size,
                "num_candidates": max(request.size * 10, 100),
                "boost": request.vector_boost,
                "filter": self._filters(request.filters),
            },
        }

    def _build_hybrid(self, request: SearchRequest) -> dict[str, Any]:
        filters = self._filters(request.filters)
        return {
            "size": request.size,
            "query": {
                "bool": {
                    "must": [
                        self._text_query(
                            query=request.query,
                            boost=request.bm25_boost
                            * self._settings.elasticsearch_hybrid_text_weight,
                        )
                    ],
                    "filter": filters,
                }
            },
            "knn": {
                "field": "content_vector",
                "query_vector": request.query_vector,
                "k": request.size,
                "num_candidates": max(request.size * 10, 100),
                "boost": request.vector_boost
                * self._settings.elasticsearch_hybrid_vector_weight,
                "filter": filters,
            },
        }

    def _text_query(self, query: str, boost: float) -> dict[str, Any]:
        return {
            "multi_match": {
                "query": query,
                "fields": ["title^2", "content"],
                "type": "best_fields",
                "operator": "or",
                "boost": boost,
            }
        }

    def _filters(self, filters: MetadataFilter) -> list[dict[str, Any]]:
        clauses: list[dict[str, Any]] = [{"term": {"tenant_id": filters.tenant_id}}]

        if filters.acl_subjects:
            clauses.append({"terms": {"acl_subjects": filters.acl_subjects}})
        if filters.source_ids:
            clauses.append({"terms": {"source_id": filters.source_ids}})
        if filters.document_ids:
            clauses.append({"terms": {"document_id": filters.document_ids}})
        if filters.source_types:
            clauses.append({"terms": {"source_type": filters.source_types}})
        if filters.tags:
            clauses.append({"terms": {"tags": filters.tags}})
        if filters.classifications:
            clauses.append({"terms": {"classification": filters.classifications}})

        for key, value in filters.metadata.items():
            clauses.append({"term": {f"metadata.{key}": value}})

        return clauses
