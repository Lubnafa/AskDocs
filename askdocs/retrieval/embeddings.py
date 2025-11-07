"""Embedding utilities."""

from __future__ import annotations

from functools import lru_cache

from langchain.embeddings.base import Embeddings
from langchain_google_genai import GoogleGenerativeAIEmbeddings

from askdocs.utils.settings import get_settings


@lru_cache(maxsize=1)
def get_embeddings() -> Embeddings:
    """Return the configured embeddings client."""

    settings = get_settings()
    return GoogleGenerativeAIEmbeddings(
        model=settings.gemini_model,
        google_api_key=settings.gemini_api_key,
        task_type="retrieval_document",
    )


