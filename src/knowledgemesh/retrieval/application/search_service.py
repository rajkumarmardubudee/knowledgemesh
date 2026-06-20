from knowledgemesh.core.config import Settings
from knowledgemesh.core.exceptions import ApiError
from knowledgemesh.retrieval.domain.models import SearchMode, SearchRequest, SearchResponse
from knowledgemesh.retrieval.domain.ports import DocumentChunkRepository


class SearchService:
    def __init__(self, repository: DocumentChunkRepository, settings: Settings) -> None:
        self._repository = repository
        self._settings = settings

    async def create_index(self) -> None:
        await self._repository.create_index()

    async def search(self, request: SearchRequest) -> SearchResponse:
        if request.mode in {SearchMode.VECTOR, SearchMode.HYBRID} and request.query_vector is None:
            raise ApiError(
                code="query_vector_required",
                message=f"query_vector is required for {request.mode.value} search.",
                status_code=422,
            )

        if request.query_vector is not None:
            expected = self._settings.elasticsearch_vector_dimensions
            actual = len(request.query_vector)
            if actual != expected:
                raise ApiError(
                    code="invalid_vector_dimensions",
                    message=f"Expected query_vector with {expected} dimensions, received {actual}.",
                    status_code=422,
                    details={"expected": expected, "actual": actual},
                )

        return await self._repository.search(request)
