from knowledgemesh.retrieval.application.search_service import SearchService
from knowledgemesh.retrieval.domain.models import RetrievalContext, SearchRequest


class RetrievalService:
    def __init__(self, search_service: SearchService) -> None:
        self._search_service = search_service

    async def build_context(self, request: SearchRequest) -> RetrievalContext:
        search_response = await self._search_service.search(request)
        citations = [
            {
                "document_id": hit.document_id,
                "chunk_id": hit.chunk_id,
                "title": hit.title,
                "citation_url": hit.citation_url,
                "score": hit.score,
            }
            for hit in search_response.hits
        ]

        return RetrievalContext(
            query=request.query,
            chunks=search_response.hits,
            citations=citations,
        )
