from functools import lru_cache
from pathlib import Path

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    app_name: str = Field(default="mortgage-mcp-enterprise", alias="APP_NAME")
    environment: str = Field(default="development", alias="ENVIRONMENT")
    api_host: str = Field(default="0.0.0.0", alias="API_HOST")
    api_port: int = Field(default=8000, alias="API_PORT")

    mount_mcp_http_on_api: bool = Field(default=True, alias="MOUNT_MCP_HTTP_ON_API")
    mcp_http_mount_path: str = Field(default="/mcp", alias="MCP_HTTP_MOUNT_PATH")
    mcp_http_host: str = Field(default="0.0.0.0", alias="MCP_HTTP_HOST")
    mcp_http_port: int = Field(default=8001, alias="MCP_HTTP_PORT")

    metadata_dir: Path = Field(default=Path("metadata"), alias="METADATA_DIR")
    faiss_index_dir: Path = Field(default=Path("data/faiss"), alias="FAISS_INDEX_DIR")

    gemini_api_key: str = Field(default="", alias="GEMINI_API_KEY")
    gemini_model_generate: str = Field(default="gemini-2.0-flash", alias="GEMINI_MODEL_GENERATE")
    gemini_model_embed: str = Field(default="models/text-embedding-004", alias="GEMINI_MODEL_EMBED")
    gemini_timeout_seconds: float = Field(default=60.0, alias="GEMINI_TIMEOUT_SECONDS")

    rag_top_k_default: int = Field(default=8, alias="RAG_TOP_K_DEFAULT")
    rag_min_score: float = Field(default=0.25, alias="RAG_MIN_SCORE")
    embedding_dimension: int = Field(default=768, alias="EMBEDDING_DIMENSION")

    otel_exporter_otlp_endpoint: str = Field(default="", alias="OTEL_EXPORTER_OTLP_ENDPOINT")
    otel_service_name: str = Field(default="mortgage-api", alias="OTEL_SERVICE_NAME")


@lru_cache
def get_settings() -> Settings:
    return Settings()
