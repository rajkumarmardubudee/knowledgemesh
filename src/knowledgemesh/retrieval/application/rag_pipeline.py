from time import perf_counter

from knowledgemesh.core.exceptions import ApiError
from knowledgemesh.embeddings.application.embedding_service import EmbeddingService
from knowledgemesh.embeddings.domain.models import EmbeddingRequest
from knowledgemesh.retrieval.application.citations import CitationGenerator
from knowledgemesh.retrieval.application.context_compression import ContextCompressor
from knowledgemesh.retrieval.application.reranker import RetrievalReranker
from knowledgemesh.retrieval.application.search_service import SearchService
from knowledgemesh.retrieval.domain.models import (
    RagPipelineRequest,
    RagPipelineResponse,
    SearchMode,
    SearchRequest,
)


class EnterpriseRagPipeline:
    def __init__(
        self,
        *,
        search_service: SearchService,
        embedding_service: EmbeddingService,
        reranker: RetrievalReranker,
        compressor: ContextCompressor,
        citation_generator: CitationGenerator,
    ) -> None:
        self._search_service = search_service
        self._embedding_service = embedding_service
        self._reranker = reranker
        self._compressor = compressor
        self._citation_generator = citation_generator

    async def retrieve(self, request: RagPipelineRequest) -> RagPipelineResponse:
        started = perf_counter()
        query_vector = await self._query_vector(request)
        search_request = SearchRequest(
            query=request.query,
            mode=request.mode,
            filters=request.filters,
            query_vector=query_vector,
            size=max(request.candidate_size, request.size),
        )
        search_response = await self._search_service.search(search_request)
        reranked = self._reranker.rerank(
            query=request.query,
            hits=search_response.hits,
            strategy=request.rerank_strategy,
        )[: request.size]
        compressed_chunks = self._compressor.compress(
            query=request.query,
            ranked_hits=reranked,
            max_context_chars=request.max_context_chars,
            max_chunk_chars=request.max_chunk_chars,
            strategy=request.compression_strategy,
        )
        context = self._compressor.build_context(compressed_chunks)
        citations = self._citation_generator.generate(
            compressed_chunks=compressed_chunks,
            hits=[hit for hit, _score in reranked],
        )

        took_ms = search_response.took_ms
        if took_ms is None:
            took_ms = int((perf_counter() - started) * 1000)

        return RagPipelineResponse(
            query=request.query,
            mode=request.mode,
            total_candidates=len(search_response.hits),
            returned_chunks=len(compressed_chunks),
            context=context,
            chunks=compressed_chunks,
            citations=citations,
            raw_hits=search_response.hits if request.include_raw_hits else [],
            took_ms=took_ms,
        )

    async def _query_vector(self, request: RagPipelineRequest) -> list[float] | None:
        if request.mode == SearchMode.BM25:
            return None

        embedding_response = await self._embedding_service.embed(
            EmbeddingRequest(texts=[request.query])
        )
        if not embedding_response.embeddings:
            raise ApiError(
                code="query_embedding_failed",
                message="Query embedding provider returned no embeddings.",
                status_code=502,
            )
        return embedding_response.embeddings[0].vector
