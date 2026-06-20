from functools import lru_cache
from typing import Literal

from pydantic import AnyHttpUrl, Field
from pydantic_settings import BaseSettings, SettingsConfigDict


Environment = Literal["local", "dev", "test", "staging", "prod"]
LogLevel = Literal["DEBUG", "INFO", "WARNING", "ERROR", "CRITICAL"]
EmbeddingProviderName = Literal["internal", "openai_compatible", "local"]


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        env_prefix="KM_",
        extra="ignore",
        case_sensitive=False,
    )

    app_name: str = "KnowledgeMesh API"
    app_version: str = "0.1.0"
    environment: Environment = "local"
    debug: bool = False

    api_v1_prefix: str = "/api/v1"
    docs_url: str | None = "/docs"
    redoc_url: str | None = "/redoc"
    openapi_url: str | None = "/openapi.json"

    host: str = "0.0.0.0"
    port: int = 8000
    allowed_origins: list[AnyHttpUrl | str] = Field(default_factory=lambda: ["http://localhost:3000"])
    trusted_hosts: list[str] = Field(
        default_factory=lambda: ["localhost", "127.0.0.1", "testserver", "*.local"]
    )

    log_level: LogLevel = "INFO"
    log_json: bool = True

    request_id_header: str = "x-request-id"
    correlation_id_header: str = "x-correlation-id"

    telemetry_enabled: bool = True
    otel_service_name: str = "knowledgemesh-api"
    otel_exporter_otlp_endpoint: str | None = None
    otel_exporter_otlp_insecure: bool = True
    otel_console_exporter_enabled: bool = False
    metrics_enabled: bool = True
    metrics_path: str = "/metrics"
    metrics_http_duration_buckets: list[float] = Field(
        default_factory=lambda: [0.005, 0.01, 0.025, 0.05, 0.1, 0.25, 0.5, 1.0, 2.5, 5.0]
    )

    readiness_timeout_seconds: float = 2.0

    database_url: str | None = None
    elasticsearch_url: str = "http://localhost:9200"
    elasticsearch_api_key: str | None = None
    elasticsearch_username: str | None = None
    elasticsearch_password: str | None = None
    elasticsearch_verify_certs: bool = True
    elasticsearch_request_timeout_seconds: float = 30.0
    elasticsearch_document_chunks_index: str = "km-document-chunks-v1"
    elasticsearch_vector_dimensions: int = 1536
    elasticsearch_default_result_size: int = 10
    elasticsearch_hybrid_text_weight: float = 0.55
    elasticsearch_hybrid_vector_weight: float = 0.45

    embedding_provider: EmbeddingProviderName = "local"
    embedding_model: str = "knowledgemesh-local-hash-v1"
    embedding_dimensions: int = 1536
    embedding_batch_size: int = 64
    embedding_cache_max_entries: int = 10000
    embedding_cache_ttl_seconds: int = 3600
    embedding_retry_attempts: int = 3
    embedding_retry_base_delay_seconds: float = 0.25
    embedding_request_timeout_seconds: float = 30.0

    internal_embedding_url: str | None = None
    internal_embedding_api_key: str | None = None

    openai_embedding_base_url: str = "https://api.openai.com/v1"
    openai_embedding_api_key: str | None = None

    ingestion_chunk_size: int = 1200
    ingestion_chunk_overlap: int = 200
    ingestion_retry_attempts: int = 3
    ingestion_retry_base_delay_seconds: float = 0.25
    ingestion_max_document_bytes: int = 25 * 1024 * 1024

    code_intelligence_index: str = "km-code-intelligence-v1"
    code_intelligence_workspace_dir: str = ".km-workspaces/repositories"
    code_intelligence_max_file_bytes: int = 1_000_000
    code_intelligence_include_extensions: list[str] = Field(
        default_factory=lambda: [".py", ".ts", ".tsx", ".js", ".jsx", ".java", ".go", ".md"]
    )
    code_intelligence_exclude_dirs: list[str] = Field(
        default_factory=lambda: [
            ".git",
            "node_modules",
            ".venv",
            "venv",
            "dist",
            "build",
            "target",
            "__pycache__",
        ]
    )
    gitlab_base_url: str | None = None
    gitlab_token: str | None = None
    git_command: str = "git"

    workflow_max_retries: int = 2
    workflow_checkpoint_enabled: bool = True

    auth_enabled: bool = False
    auth_issuer: str | None = None
    auth_audience: str | None = None
    auth_jwks_url: str | None = None
    auth_oidc_discovery_url: str | None = None
    auth_hs256_secret: str | None = None
    auth_required_scopes: list[str] = Field(default_factory=list)
    auth_public_paths: list[str] = Field(
        default_factory=lambda: [
            "/docs",
            "/redoc",
            "/openapi.json",
            "/metrics",
            "/api/v1/health",
            "/api/v1/health/live",
            "/api/v1/health/ready",
        ]
    )


@lru_cache
def get_settings() -> Settings:
    return Settings()
