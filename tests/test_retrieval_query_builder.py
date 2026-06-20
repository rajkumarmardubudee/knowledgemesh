from knowledgemesh.core.config import Settings
from knowledgemesh.retrieval.domain.models import MetadataFilter, SearchMode, SearchRequest
from knowledgemesh.retrieval.infrastructure.query_builder import ElasticsearchQueryBuilder


def test_bm25_query_contains_text_and_metadata_filters() -> None:
    builder = ElasticsearchQueryBuilder(Settings())
    request = SearchRequest(
        query="incident runbook",
        mode=SearchMode.BM25,
        filters=MetadataFilter(
            tenant_id="tenant-a",
            source_types=["markdown"],
            tags=["sre"],
            metadata={"system": "payments"},
        ),
    )

    query = builder.build(request)

    filters = query["query"]["bool"]["filter"]
    assert {"term": {"tenant_id": "tenant-a"}} in filters
    assert {"terms": {"source_type": ["markdown"]}} in filters
    assert {"terms": {"tags": ["sre"]}} in filters
    assert {"term": {"metadata.system": "payments"}} in filters


def test_hybrid_query_contains_bm25_and_knn() -> None:
    settings = Settings(elasticsearch_vector_dimensions=3)
    builder = ElasticsearchQueryBuilder(settings)
    request = SearchRequest(
        query="architecture decision",
        mode=SearchMode.HYBRID,
        query_vector=[0.1, 0.2, 0.3],
        filters=MetadataFilter(tenant_id="tenant-a", acl_subjects=["group:architects"]),
    )

    query = builder.build(request)

    assert "query" in query
    assert "knn" in query
    assert query["knn"]["field"] == "content_vector"
    assert query["knn"]["query_vector"] == [0.1, 0.2, 0.3]
    assert {"terms": {"acl_subjects": ["group:architects"]}} in query["knn"]["filter"]
