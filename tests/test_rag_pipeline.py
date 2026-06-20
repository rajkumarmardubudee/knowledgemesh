import asyncio
from dataclasses import dataclass, field

from knowledgemesh.embeddings.domain.models import (
    EmbeddingRequest,
    EmbeddingResponse,
    EmbeddingVector,
)
from knowledgemesh.retrieval.application.citations import CitationGenerator
from knowledgemesh.retrieval.application.context_compression import ContextCompressor
from knowledgemesh.retrieval.application.rag_pipeline import EnterpriseRagPipeline
from knowledgemesh.retrieval.application.reranker import RetrievalReranker
from knowledgemesh.retrieval.domain.models import (
    CompressionStrategy,
    MetadataFilter,
    RagPipelineRequest,
    SearchHit,
    SearchMode,
    SearchRequest,
    SearchResponse,
)


def test_bm25_rag_pipeline_reranks_compresses_and_cites() -> None:
    asyncio.run(_test_bm25_rag_pipeline_reranks_compresses_and_cites())


async def _test_bm25_rag_pipeline_reranks_compresses_and_cites() -> None:
    search_service = FakeSearchService(
        hits=[
            _hit("chunk-1", "Generic deployment note.", 9.0),
            _hit(
                "chunk-2",
                "Payments incident runbook. Restart worker queues. Verify dashboards.",
                5.0,
            ),
        ]
    )
    embedding_service = FakeEmbeddingService()
    pipeline = _pipeline(search_service, embedding_service)

    response = await pipeline.retrieve(
        RagPipelineRequest(
            query="payments incident runbook dashboards",
            mode=SearchMode.BM25,
            filters=MetadataFilter(tenant_id="tenant-a", tags=["incident"]),
            size=1,
            candidate_size=2,
            max_context_chars=1000,
        )
    )

    assert embedding_service.requests == []
    assert search_service.requests[0].mode == SearchMode.BM25
    assert search_service.requests[0].filters.tags == ["incident"]
    assert response.returned_chunks == 1
    assert response.chunks[0].chunk_id == "chunk-2"
    assert response.citations[0].citation_id == "C1"
    assert "[C1]" in response.context


def test_hybrid_rag_pipeline_embeds_query_before_search() -> None:
    asyncio.run(_test_hybrid_rag_pipeline_embeds_query_before_search())


async def _test_hybrid_rag_pipeline_embeds_query_before_search() -> None:
    search_service = FakeSearchService(hits=[_hit("chunk-1", "Architecture decision.", 1.0)])
    embedding_service = FakeEmbeddingService(vector=[0.2, 0.4, 0.6])
    pipeline = _pipeline(search_service, embedding_service)

    response = await pipeline.retrieve(
        RagPipelineRequest(
            query="architecture decision",
            mode=SearchMode.HYBRID,
            filters=MetadataFilter(tenant_id="tenant-a"),
            size=1,
            candidate_size=4,
            include_raw_hits=True,
        )
    )

    assert embedding_service.requests == ["architecture decision"]
    assert search_service.requests[0].query_vector == [0.2, 0.4, 0.6]
    assert search_service.requests[0].size == 4
    assert response.raw_hits[0].chunk_id == "chunk-1"


def test_context_compressor_extracts_relevant_sentences() -> None:
    compressor = ContextCompressor()
    hit = _hit(
        "chunk-1",
        "Ignore this sentence. Payments API failed during deployment. "
        "Restart unrelated services. Verify payments dashboards after recovery.",
        1.0,
    )

    chunks = compressor.compress(
        query="payments dashboards",
        ranked_hits=[(hit, 1.0)],
        max_context_chars=500,
        max_chunk_chars=120,
        strategy=CompressionStrategy.EXTRACTIVE,
    )

    assert "Payments API failed" in chunks[0].content
    assert "Verify payments dashboards" in chunks[0].content


def _pipeline(
    search_service: "FakeSearchService",
    embedding_service: "FakeEmbeddingService",
) -> EnterpriseRagPipeline:
    return EnterpriseRagPipeline(
        search_service=search_service,
        embedding_service=embedding_service,
        reranker=RetrievalReranker(),
        compressor=ContextCompressor(),
        citation_generator=CitationGenerator(),
    )


def _hit(chunk_id: str, content: str, score: float) -> SearchHit:
    return SearchHit(
        tenant_id="tenant-a",
        document_id="doc-a",
        chunk_id=chunk_id,
        content=content,
        score=score,
        title="Runbook",
        source_id="source-a",
        source_type="markdown",
        tags=["incident"],
        citation_url="https://example.test/runbook",
        metadata={"system": "payments"},
    )


@dataclass
class FakeSearchService:
    hits: list[SearchHit]
    requests: list[SearchRequest] = field(default_factory=list)

    async def search(self, request: SearchRequest) -> SearchResponse:
        self.requests.append(request)
        return SearchResponse(
            mode=request.mode,
            took_ms=7,
            total=len(self.hits),
            hits=self.hits,
        )


@dataclass
class FakeEmbeddingService:
    vector: list[float] = field(default_factory=lambda: [0.1, 0.2, 0.3])
    requests: list[str] = field(default_factory=list)

    async def embed(self, request: EmbeddingRequest) -> EmbeddingResponse:
        self.requests.extend(request.texts)
        return EmbeddingResponse(
            provider="fake",
            model="fake-model",
            dimensions=len(self.vector),
            embeddings=[
                EmbeddingVector(
                    index=0,
                    text=request.texts[0],
                    vector=self.vector,
                )
            ],
        )
