from functools import lru_cache
from typing import Any, Literal
from urllib.parse import urlsplit

from pydantic import Field, SecretStr, field_validator, model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore", hide_input_in_errors=True)

    @field_validator("llm_input_price_per_million", "llm_output_price_per_million", mode="before")
    @classmethod
    def optional_price(cls, value: Any) -> Any:
        return None if value == "" else value

    database_url: str
    service_role: Literal["api", "worker", "dispatcher", "bootstrap"] = "api"
    jwt_secret: SecretStr = SecretStr("")
    migration_database_url: SecretStr = SecretStr("")
    runtime_database_password: SecretStr = SecretStr("")
    worker_database_password: SecretStr = SecretStr("")
    jwt_issuer: str = "smartrag-pro"
    jwt_audience: str = "smartrag-pro-api"
    access_token_minutes: int = Field(default=30, ge=1, le=1440)
    refresh_token_days: int = Field(default=14, ge=1, le=30)
    browser_app_url: str = "http://localhost:8501"
    browser_login_origin: str = "http://localhost:8000"
    max_documents_per_user: int = Field(default=100, ge=1, le=1000)
    max_storage_bytes_per_user: int = Field(default=500 * 1024 * 1024, ge=1024)
    max_active_jobs_per_user: int = Field(default=3, ge=1, le=10)
    max_derived_bytes_per_document: int = Field(default=256 * 1024 * 1024, ge=1024)
    max_pdf_objects: int = Field(default=50000, ge=100, le=200000)
    max_pdf_image_pixels: int = Field(default=20_000_000, ge=1000, le=100_000_000)
    max_pdf_stream_bytes: int = Field(default=256 * 1024 * 1024, ge=1024)
    max_pdf_expansion_ratio: int = Field(default=200, ge=1, le=1000)
    security_block_threshold: int = Field(default=80, ge=60, le=100)
    security_audit_retention_days: int = Field(default=90, ge=7, le=365)
    allowed_hosts: list[str] = ["localhost", "127.0.0.1", "api", "testserver"]
    cors_origins: list[str] = []
    require_https: bool = False
    clamav_enabled: bool = False
    clamav_host: str = "clamav"
    clamav_port: int = 3310
    gemini_api_key: SecretStr = SecretStr("")
    gemini_model: str = "gemini-3.8-flash"
    embedding_provider: Literal["google", "openai", "local"] = "google"
    embedding_model: str = "models/gemini-embedding-001"
    embedding_dimensions: int = Field(default=768, ge=1, le=4096)
    openai_api_key: SecretStr = SecretStr("")
    qdrant_url: str = "http://localhost:6333"
    qdrant_api_key: SecretStr = SecretStr("")
    qdrant_collection: str = "smartrag_google_768_v1"
    redis_url: str = "redis://localhost:6379/0"
    s3_endpoint: str = "http://localhost:9000"
    s3_access_key: str = "smartrag"
    s3_secret_key: SecretStr
    s3_bucket: str = "smartrag-documents"
    s3_region: str = "us-east-1"
    max_upload_bytes: int = Field(default=20 * 1024 * 1024, ge=1024, le=100 * 1024 * 1024)
    max_pdf_pages: int = Field(default=1000, ge=1, le=5000)
    parser_engine: Literal["docling", "pymupdf"] = "docling"
    docling_artifacts_path: str | None = None
    extraction_mode: Literal["auto", "text-first", "ocr-enabled", "enhanced-multimodal"] = "auto"
    ocr_backend: Literal["tesseract", "disabled"] = "tesseract"
    ocr_language: str = "eng"
    tesseract_cmd: str = "tesseract"
    ocr_timeout_seconds: int = Field(default=60, ge=1, le=300)
    render_max_dimension: int = Field(default=1800, ge=256, le=3000)
    render_dpi: int = Field(default=150, ge=72, le=300)
    max_figures_per_page: int = Field(default=8, ge=0, le=30)
    vision_enabled: bool = False
    vision_model: str = "gemini-3.8-flash"
    max_vision_calls: int = Field(default=6, ge=0, le=50)
    chunk_tokens: int = Field(default=450, ge=100, le=2000)
    chunk_overlap_tokens: int = Field(default=50, ge=0, le=99)
    embedding_batch_size: int = Field(default=16, ge=1, le=64)
    embedding_version: str = "v1"
    local_embedding_model: str = "sentence-transformers/all-MiniLM-L6-v2"
    ingestion_timeout_seconds: int = Field(default=3600, ge=30, le=14400)
    ingestion_max_attempts: int = Field(default=3, ge=1, le=10)
    page_timeout_seconds: int = Field(default=180, ge=10, le=600)
    max_extracted_characters: int = Field(default=20_000_000, ge=1000)
    chat_context_tokens: int = Field(default=10000, ge=2000, le=32000)
    chat_history_tokens: int = Field(default=1800, ge=200, le=6000)
    chat_summary_tokens: int = Field(default=800, ge=100, le=3000)
    chat_evidence_tokens: int = Field(default=4000, ge=500, le=12000)
    chat_recent_messages: int = Field(default=12, ge=2, le=40)
    chat_recall_messages: int = Field(default=6, ge=1, le=20)
    chat_summary_batch: int = Field(default=100, ge=2, le=200)
    chat_query_model: str | None = None
    chat_llm_rewrite: bool = False
    chat_trace_queries: bool = False
    environment: Literal["production", "development"] = "production"
    retrieval_mode: Literal["dense", "bm25", "hybrid", "hybrid_rerank"] = "dense"
    retrieval_candidates: int = Field(default=24, ge=10, le=100)
    retrieval_lexical_weight: float = Field(default=0.5, ge=0, le=1)
    retrieval_rrf_k: int = Field(default=60, ge=1, le=100)
    retrieval_rerank_candidates: int = Field(default=24, ge=1, le=100)
    retrieval_deduplicate: bool = False
    query_embedding_cache_size: int = Field(default=128, ge=0, le=1000)
    query_embedding_cache_ttl: int = Field(default=300, ge=1, le=3600)
    telemetry_enabled: bool = False
    telemetry_sample_ratio: float = Field(default=0.1, ge=0, le=1)
    langfuse_enabled: bool = False
    langfuse_export_consent: bool = False
    langfuse_capture_content: bool = False
    langfuse_base_url: str = "https://cloud.langfuse.com"
    langfuse_project_id: str = ""
    langfuse_public_key: SecretStr = SecretStr("")
    langfuse_secret_key: SecretStr = SecretStr("")
    llm_input_price_per_million: float | None = Field(default=None, ge=0)
    llm_output_price_per_million: float | None = Field(default=None, ge=0)
    database_pool_size: int = Field(default=5, ge=1, le=30)
    database_max_overflow: int = Field(default=5, ge=0, le=30)

    @property
    def langfuse_endpoint(self) -> str:
        return self.langfuse_base_url.rstrip("/") + "/api/public/otel/v1/traces"

    @model_validator(mode="after")
    def secure_configuration(self) -> "Settings":
        for origin in (self.browser_app_url, self.browser_login_origin):
            url = urlsplit(origin)
            if (
                not url.hostname
                or url.username
                or url.password
                or url.query
                or url.fragment
                or url.path not in {"", "/"}
                or (
                    url.scheme != "https"
                    and not (url.scheme == "http" and url.hostname in {"localhost", "127.0.0.1"})
                )
                or (self.require_https and url.scheme != "https")
            ):
                raise ValueError("Browser origins must use HTTPS or local loopback HTTP")
        if (
            urlsplit(self.browser_app_url).hostname != urlsplit(self.browser_login_origin).hostname
            or urlsplit(self.browser_app_url).scheme != urlsplit(self.browser_login_origin).scheme
        ):
            raise ValueError("Browser login and application must share a hostname")
        secret = self.jwt_secret.get_secret_value()
        if self.service_role == "api" and (len(secret) < 32 or "CHANGE_ME" in secret):
            raise ValueError("JWT_SECRET must be a unique random secret of at least 32 characters")
        if "CHANGE_ME" in self.s3_secret_key.get_secret_value():
            raise ValueError("Configure S3_SECRET_KEY")
        if self.langfuse_enabled and (
            not self.langfuse_export_consent
            or not self.telemetry_enabled
            or not self.langfuse_project_id.strip()
            or not self.langfuse_public_key.get_secret_value()
            or not self.langfuse_secret_key.get_secret_value()
        ):
            raise ValueError(
                "Langfuse requires explicit metadata export consent and configured keys"
            )
        if self.langfuse_enabled:
            url = urlsplit(self.langfuse_base_url)
            if (
                url.scheme != "https"
                or url.netloc
                not in {
                    "cloud.langfuse.com",
                    "us.cloud.langfuse.com",
                    "jp.cloud.langfuse.com",
                    "hipaa.cloud.langfuse.com",
                }
                or url.path not in {"", "/"}
                or url.query
                or url.fragment
            ):
                raise ValueError("Configure the HTTPS Langfuse Cloud base URL for your region")
        if self.langfuse_capture_content and not self.langfuse_enabled:
            raise ValueError("Content capture requires enabled Langfuse and export consent")
        if self.environment == "production" and (
            "*" in self.allowed_hosts or "*" in self.cors_origins
        ):
            raise ValueError("Production host/CORS wildcards are forbidden")
        return self


@lru_cache
def get_settings() -> Settings:
    return Settings()  # type: ignore[call-arg]
