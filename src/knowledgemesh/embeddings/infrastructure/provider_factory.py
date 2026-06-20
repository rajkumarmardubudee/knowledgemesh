from knowledgemesh.core.config import Settings
from knowledgemesh.core.exceptions import ApiError
from knowledgemesh.embeddings.domain.ports import EmbeddingProvider
from knowledgemesh.embeddings.infrastructure.local_provider import LocalHashEmbeddingProvider
from knowledgemesh.embeddings.infrastructure.rest_provider import (
    InternalRestEmbeddingProvider,
    OpenAICompatibleEmbeddingProvider,
)


class EmbeddingProviderFactory:
    def __init__(self, settings: Settings) -> None:
        self._settings = settings

    def create(self) -> EmbeddingProvider:
        if self._settings.embedding_provider == "local":
            return LocalHashEmbeddingProvider(
                model=self._settings.embedding_model,
                dimensions=self._settings.embedding_dimensions,
            )

        if self._settings.embedding_provider == "internal":
            if not self._settings.internal_embedding_url:
                raise ApiError(
                    code="internal_embedding_url_required",
                    message="KM_INTERNAL_EMBEDDING_URL is required for the internal embedding provider.",
                    status_code=500,
                )
            return InternalRestEmbeddingProvider(
                url=self._settings.internal_embedding_url,
                api_key=self._settings.internal_embedding_api_key,
                model=self._settings.embedding_model,
                dimensions=self._settings.embedding_dimensions,
                timeout_seconds=self._settings.embedding_request_timeout_seconds,
            )

        if self._settings.embedding_provider == "openai_compatible":
            if not self._settings.openai_embedding_api_key:
                raise ApiError(
                    code="openai_embedding_api_key_required",
                    message="KM_OPENAI_EMBEDDING_API_KEY is required for the OpenAI-compatible provider.",
                    status_code=500,
                )
            return OpenAICompatibleEmbeddingProvider(
                base_url=self._settings.openai_embedding_base_url,
                api_key=self._settings.openai_embedding_api_key,
                model=self._settings.embedding_model,
                dimensions=self._settings.embedding_dimensions,
                timeout_seconds=self._settings.embedding_request_timeout_seconds,
            )

        raise ApiError(
            code="unsupported_embedding_provider",
            message="Unsupported embedding provider.",
            status_code=500,
            details={"provider": self._settings.embedding_provider},
        )
