"""OPIA Configuration Management.

Loads configuration from config.yaml and environment variables.
"""

import os
from functools import lru_cache
from pathlib import Path

import yaml
from pydantic import BaseModel, Field
from pydantic_settings import BaseSettings, SettingsConfigDict


def resolve_env_var(value: str) -> str:
    """Resolve environment variable references in config values.

    Supports ${VAR_NAME} syntax.
    """
    if isinstance(value, str) and value.startswith("${") and value.endswith("}"):
        env_var = value[2:-1]
        return os.getenv(env_var, "")
    return value


class AppConfig(BaseModel):
    """Application configuration."""

    name: str = "OPIA"
    version: str = "1.0.0"
    host: str = "0.0.0.0"
    port: int = 8000
    debug: bool = False
    secret_key: str = ""


class DatabaseConfig(BaseModel):
    """Database configuration."""

    url: str = "postgresql+asyncpg://user:pass@localhost:5432/opia"
    pool_size: int = 10
    max_overflow: int = 20


class ChromaDBConfig(BaseModel):
    """ChromaDB configuration."""

    persist_directory: str = "./storage/chromadb"
    collection_name: str = "documents"


class StorageLocalConfig(BaseModel):
    """Local storage configuration."""

    documents_path: str = "./storage/documents"


class StorageS3Config(BaseModel):
    """S3 storage configuration."""

    bucket: str = "opia-documents"
    region: str = "ap-northeast-1"


class StorageConfig(BaseModel):
    """Storage configuration."""

    provider: str = "local"
    local: StorageLocalConfig = Field(default_factory=StorageLocalConfig)
    s3: StorageS3Config = Field(default_factory=StorageS3Config)


class EmbeddingModelConfig(BaseModel):
    """Embedding model configuration."""

    provider: str = "cohere"
    model: str = "embed-multilingual-v3"
    dimension: int = 1024
    api_key: str = ""
    local_path: str = "./models/multilingual-e5-small"


class ChunkingConfig(BaseModel):
    """Chunking configuration."""

    chunk_size: int = 512
    chunk_overlap: int = 64


class RetrievalConfig(BaseModel):
    """Retrieval configuration."""

    hybrid_search: bool = True
    rrf_k: int = 60
    top_k: int = 10
    final_k: int = 5
    similarity_threshold: float = 0.7


class GenerationConfig(BaseModel):
    """Generation configuration."""

    provider: str = "openai"
    model: str = "gpt-4o-mini"
    api_key: str = ""
    api_base: str = "https://api.openai.com/v1"
    temperature: float = 0.3
    max_tokens: int = 2048


class RAGConfig(BaseModel):
    """RAG configuration."""

    embedding_model: EmbeddingModelConfig = Field(default_factory=EmbeddingModelConfig)
    chunking: ChunkingConfig = Field(default_factory=ChunkingConfig)
    retrieval: RetrievalConfig = Field(default_factory=RetrievalConfig)
    generation: GenerationConfig = Field(default_factory=GenerationConfig)


class AuthConfig(BaseModel):
    """Authentication configuration."""

    jwt_secret: str = Field(default="", min_length=1)
    jwt_algorithm: str = "HS256"
    access_token_expire_minutes: int = 1440
    refresh_token_expire_days: int = 7
    password_bcrypt_rounds: int = 12

    @property
    def is_secret_set(self) -> bool:
        """Check if jwt_secret is properly configured."""
        return len(self.jwt_secret) >= 32


class I18nConfig(BaseModel):
    """Internationalization configuration."""

    default_locale: str = "en"
    supported_locales: list[str] = ["en", "ja"]


class LoggingConfig(BaseModel):
    """Logging configuration."""

    level: str = "INFO"
    format: str = "json"


class Settings(BaseSettings):
    """Application settings loaded from config.yaml."""

    model_config = SettingsConfigDict(
        env_prefix="",
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    app: AppConfig = Field(default_factory=AppConfig)
    database: DatabaseConfig = Field(default_factory=DatabaseConfig)
    chromadb: ChromaDBConfig = Field(default_factory=ChromaDBConfig)
    storage: StorageConfig = Field(default_factory=StorageConfig)
    rag: RAGConfig = Field(default_factory=RAGConfig)
    auth: AuthConfig = Field(default_factory=AuthConfig)
    i18n: I18nConfig = Field(default_factory=I18nConfig)
    logging: LoggingConfig = Field(default_factory=LoggingConfig)


def load_config_from_yaml(config_path: str | None = None) -> dict:
    """Load configuration from YAML file."""
    if config_path is None:
        # config.yaml is at project root: C:/OPAI/config.yaml
        # __file__ is C:/OPAI/backend/app/config.py
        # parent.parent = C:/OPAI/backend -> parent.parent.parent = C:/OPAI
        config_path = Path(__file__).parent.parent.parent / "config.yaml"
    else:
        config_path = Path(config_path)

    if not config_path.exists():
        return {}

    with open(config_path, "r", encoding="utf-8") as f:
        raw_config = yaml.safe_load(f)

    def resolve_dict(d: dict) -> dict:
        result = {}
        for key, value in d.items():
            if isinstance(value, dict):
                result[key] = resolve_dict(value)
            elif isinstance(value, list):
                result[key] = [
                    resolve_dict(v) if isinstance(v, dict) else resolve_env_var(v)
                    for v in value
                ]
            else:
                result[key] = resolve_env_var(value) if isinstance(value, str) else value
        return result

    return resolve_dict(raw_config or {})


@lru_cache
def get_settings() -> Settings:
    """Get cached settings instance."""
    config_data = load_config_from_yaml()
    return Settings(**config_data)


settings = get_settings()
