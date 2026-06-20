from dataclasses import dataclass, field
from typing import Protocol

from knowledgemesh.auth.application.auth_service import AuthService
from knowledgemesh.auth.application.rbac import RoleManager
from knowledgemesh.auth.application.token_validator import TokenValidator
from knowledgemesh.auth.infrastructure.oidc import OidcMetadataClient
from knowledgemesh.code_intelligence.application.code_intelligence_service import (
    CodeIntelligenceService,
)
from knowledgemesh.code_intelligence.infrastructure.elasticsearch_repository import (
    ElasticsearchCodeIntelligenceRepository,
)
from knowledgemesh.code_intelligence.infrastructure.git_repository import GitRepositoryClient
from knowledgemesh.code_intelligence.infrastructure.gitlab_client import GitLabClient
from knowledgemesh.code_intelligence.infrastructure.parsers import SourceCodeAnalyzer
from knowledgemesh.core.config import Settings
from knowledgemesh.embeddings.application.embedding_service import EmbeddingService
from knowledgemesh.embeddings.infrastructure.provider_factory import EmbeddingProviderFactory
from knowledgemesh.ingestion.application.ingestion_service import IngestionService
from knowledgemesh.ingestion.infrastructure.chunking import RecursiveTextChunker
from knowledgemesh.ingestion.infrastructure.metadata import DocumentMetadataExtractor
from knowledgemesh.ingestion.infrastructure.parsers import ParserRegistry
from knowledgemesh.retrieval.application.retrieval_service import RetrievalService
from knowledgemesh.retrieval.application.citations import CitationGenerator
from knowledgemesh.retrieval.application.context_compression import ContextCompressor
from knowledgemesh.retrieval.application.rag_pipeline import EnterpriseRagPipeline
from knowledgemesh.retrieval.application.reranker import RetrievalReranker
from knowledgemesh.retrieval.application.search_service import SearchService
from knowledgemesh.retrieval.infrastructure.elasticsearch_client import ElasticsearchClient
from knowledgemesh.retrieval.infrastructure.index_manager import ElasticsearchIndexManager
from knowledgemesh.retrieval.infrastructure.repositories import ElasticsearchDocumentChunkRepository
from knowledgemesh.workflows.application.workflow_service import KnowledgeMeshWorkflowService


class ReadinessCheck(Protocol):
    async def check(self) -> None:
        """Raise an exception when a dependency is not ready."""


@dataclass(slots=True)
class Container:
    settings: Settings
    _auth_service: AuthService | None = field(default=None, init=False)
    _elasticsearch_client: ElasticsearchClient | None = field(default=None, init=False)
    _index_manager: ElasticsearchIndexManager | None = field(default=None, init=False)
    _chunk_repository: ElasticsearchDocumentChunkRepository | None = field(default=None, init=False)
    _search_service: SearchService | None = field(default=None, init=False)
    _retrieval_service: RetrievalService | None = field(default=None, init=False)
    _rag_pipeline: EnterpriseRagPipeline | None = field(default=None, init=False)
    _embedding_service: EmbeddingService | None = field(default=None, init=False)
    _ingestion_service: IngestionService | None = field(default=None, init=False)
    _code_repository: ElasticsearchCodeIntelligenceRepository | None = field(
        default=None, init=False
    )
    _code_intelligence_service: CodeIntelligenceService | None = field(default=None, init=False)
    _workflow_service: KnowledgeMeshWorkflowService | None = field(default=None, init=False)

    def readiness_checks(self) -> list[ReadinessCheck]:
        return [self.elasticsearch_client]

    @property
    def auth_service(self) -> AuthService:
        if self._auth_service is None:
            role_manager = RoleManager()
            oidc_client = OidcMetadataClient(settings=self.settings)
            token_validator = TokenValidator(
                settings=self.settings,
                role_manager=role_manager,
                oidc_client=oidc_client,
            )
            self._auth_service = AuthService(
                token_validator=token_validator,
                role_manager=role_manager,
                oidc_client=oidc_client,
            )
        return self._auth_service

    @property
    def elasticsearch_client(self) -> ElasticsearchClient:
        if self._elasticsearch_client is None:
            self._elasticsearch_client = ElasticsearchClient(self.settings)
        return self._elasticsearch_client

    @property
    def index_manager(self) -> ElasticsearchIndexManager:
        if self._index_manager is None:
            self._index_manager = ElasticsearchIndexManager(
                client=self.elasticsearch_client,
                settings=self.settings,
            )
        return self._index_manager

    @property
    def chunk_repository(self) -> ElasticsearchDocumentChunkRepository:
        if self._chunk_repository is None:
            self._chunk_repository = ElasticsearchDocumentChunkRepository(
                client=self.elasticsearch_client,
                settings=self.settings,
            )
        return self._chunk_repository

    @property
    def search_service(self) -> SearchService:
        if self._search_service is None:
            self._search_service = SearchService(
                repository=self.chunk_repository,
                settings=self.settings,
            )
        return self._search_service

    @property
    def retrieval_service(self) -> RetrievalService:
        if self._retrieval_service is None:
            self._retrieval_service = RetrievalService(search_service=self.search_service)
        return self._retrieval_service

    @property
    def rag_pipeline(self) -> EnterpriseRagPipeline:
        if self._rag_pipeline is None:
            self._rag_pipeline = EnterpriseRagPipeline(
                search_service=self.search_service,
                embedding_service=self.embedding_service,
                reranker=RetrievalReranker(),
                compressor=ContextCompressor(),
                citation_generator=CitationGenerator(),
            )
        return self._rag_pipeline

    @property
    def embedding_service(self) -> EmbeddingService:
        if self._embedding_service is None:
            provider = EmbeddingProviderFactory(self.settings).create()
            self._embedding_service = EmbeddingService(provider=provider, settings=self.settings)
        return self._embedding_service

    @property
    def ingestion_service(self) -> IngestionService:
        if self._ingestion_service is None:
            self._ingestion_service = IngestionService(
                settings=self.settings,
                parser_registry=ParserRegistry(),
                metadata_extractor=DocumentMetadataExtractor(),
                chunker=RecursiveTextChunker(
                    chunk_size=self.settings.ingestion_chunk_size,
                    chunk_overlap=self.settings.ingestion_chunk_overlap,
                ),
                embedding_service=self.embedding_service,
                chunk_repository=self.chunk_repository,
            )
        return self._ingestion_service

    @property
    def code_repository(self) -> ElasticsearchCodeIntelligenceRepository:
        if self._code_repository is None:
            self._code_repository = ElasticsearchCodeIntelligenceRepository(
                client=self.elasticsearch_client,
                settings=self.settings,
            )
        return self._code_repository

    @property
    def code_intelligence_service(self) -> CodeIntelligenceService:
        if self._code_intelligence_service is None:
            self._code_intelligence_service = CodeIntelligenceService(
                settings=self.settings,
                git_repository_client=GitRepositoryClient(settings=self.settings),
                gitlab_client=GitLabClient(settings=self.settings),
                analyzer=SourceCodeAnalyzer(settings=self.settings),
                repository=self.code_repository,
            )
        return self._code_intelligence_service

    @property
    def workflow_service(self) -> KnowledgeMeshWorkflowService:
        if self._workflow_service is None:
            self._workflow_service = KnowledgeMeshWorkflowService(
                settings=self.settings,
                retrieval_service=self.retrieval_service,
                code_repository=self.code_repository,
            )
        return self._workflow_service

    async def close(self) -> None:
        if self._auth_service is not None:
            await self._auth_service.close()
        if self._code_intelligence_service is not None:
            await self._code_intelligence_service.close()
        if self._embedding_service is not None:
            await self._embedding_service.close()
        if self._elasticsearch_client is not None:
            await self._elasticsearch_client.close()
