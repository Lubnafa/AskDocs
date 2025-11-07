"""Application configuration settings."""

from __future__ import annotations

from functools import lru_cache
from typing import Literal, Optional

from pydantic import BaseSettings, Field, validator


class Settings(BaseSettings):
    """Centralized application settings loaded from environment variables."""

    gemini_api_key: str = Field(..., env="GEMINI_API_KEY")
    gemini_model: str = Field("models/gemini-1.5-pro-latest", env="GEMINI_MODEL")

    adk_project_id: Optional[str] = Field(None, env="GOOGLE_ADK_PROJECT_ID")
    adk_location: str = Field("us-central1", env="GOOGLE_ADK_LOCATION")

    vector_backend: Literal["supabase", "faiss"] = Field(
        "faiss", env="VECTOR_BACKEND"
    )

    supabase_url: Optional[str] = Field(None, env="SUPABASE_URL")
    supabase_service_role_key: Optional[str] = Field(
        None, env="SUPABASE_SERVICE_ROLE_KEY"
    )
    supabase_anon_key: Optional[str] = Field(None, env="SUPABASE_ANON_KEY")

    database_url: str = Field(..., env="DATABASE_URL")

    embedding_dimensions: int = Field(1536, env="EMBEDDING_DIMENSIONS")
    ingest_batch_size: int = Field(32, env="INGEST_BATCH_SIZE")
    top_k: int = Field(8, env="RETRIEVAL_TOP_K")

    enable_tracing: bool = Field(False, env="ENABLE_TRACING")

    class Config:
        env_file = ".env"
        env_file_encoding = "utf-8"

    @validator("vector_backend")
    @classmethod
    def validate_vector_backend(cls, value: str) -> str:
        if value == "supabase":
            return value
        if value == "faiss":
            return value
        raise ValueError("VECTOR_BACKEND must be either 'supabase' or 'faiss'")


@lru_cache(maxsize=1)
def get_settings() -> Settings:
    """Return cached application settings instance."""

    return Settings()


