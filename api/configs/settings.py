"""Application settings using Pydantic BaseSettings."""

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Application settings loaded from environment variables."""

    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore")

    # Application
    APP_ENV: str = "development"
    APP_DEBUG: bool = True

    # Database
    DATABASE_URL: str

    # Redis
    REDIS_URL: str

    # JWT
    JWT_SECRET_KEY: str
    JWT_ALGORITHM: str = "HS256"
    JWT_EXPIRE_MINUTES: int = 1440

    # DeepSeek
    DEEPSEEK_API_KEY: str
    DEEPSEEK_API_BASE: str = "https://api.deepseek.com/v1"

    # OpenAI (optional)
    OPENAI_API_KEY: str | None = None
    OPENAI_API_BASE: str | None = "https://api.openai.com/v1"

    # Anthropic (optional)
    ANTHROPIC_API_KEY: str | None = None

    # Dify
    DIFY_API_BASE: str
    DIFY_API_KEY: str

    # Langfuse (optional)
    LANGFUSE_ENABLED: bool = False
    LANGFUSE_PUBLIC_KEY: str | None = None
    LANGFUSE_SECRET_KEY: str | None = None
    LANGFUSE_HOST: str | None = "https://cloud.langfuse.com"

    # Default Model
    DEFAULT_MODEL: str = "deepseek-chat"

    # RAG Configuration
    RAG_ENABLED: bool = True
    RAG_PROMPT_STRATEGY: str = "citation"
    RAG_TOP_K: int = 5
    RAG_SCORE_THRESHOLD: float | None = None
    RAG_ENABLE_QUERY_REWRITE: bool = True
    RAG_ENABLE_POSTPROCESSING: bool = True
    RAG_MAX_CONTEXT_LENGTH: int = 4000
    RAG_SEARCH_METHOD: str = "hybrid_search"
