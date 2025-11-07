"""Vector store abstraction layer."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Iterable, List, Optional

from langchain.schema import Document
from langchain_community.vectorstores import FAISS, SupabaseVectorStore
from supabase import Client, create_client

from askdocs.retrieval.embeddings import get_embeddings
from askdocs.utils.logging import get_logger
from askdocs.utils.settings import get_settings


logger = get_logger(__name__)


class VectorStoreAdapter:
    """Base adapter interface."""

    def add_documents(
        self, documents: Iterable[Document]
    ) -> List[str]:  # pragma: no cover - interface
        raise NotImplementedError

    def similarity_search(
        self, query: str, k: int
    ) -> List[Document]:  # pragma: no cover - interface
        raise NotImplementedError

    def as_retriever(self, search_kwargs: Optional[dict] = None):  # pragma: no cover
        raise NotImplementedError


class SupabaseAdapter(VectorStoreAdapter):
    """Supabase vector store adapter."""

    def __init__(self, client: Client, table_name: str = "documents_embeddings"):
        self.client = client
        self.table_name = table_name
        self._store = SupabaseVectorStore(
            client=client,
            table_name=table_name,
            embedding=get_embeddings(),
        )

    def add_documents(self, documents: Iterable[Document]) -> List[str]:
        return self._store.add_documents(list(documents))

    def similarity_search(self, query: str, k: int) -> List[Document]:
        return self._store.similarity_search(query, k=k)

    def as_retriever(self, search_kwargs: Optional[dict] = None):
        return self._store.as_retriever(search_kwargs=search_kwargs)


class FaissAdapter(VectorStoreAdapter):
    """Local FAISS-backed vector store."""

    def __init__(self, persist_dir: Path = Path("storage/faiss")):
        self.persist_dir = persist_dir
        self.persist_dir.mkdir(parents=True, exist_ok=True)
        self.index_path = self.persist_dir / "index.faiss"
        self.store = self._load_store()

    def _load_store(self) -> FAISS:
        if self.index_path.exists():
            logger.info("Loading FAISS index", path=str(self.index_path))
            return FAISS.load_local(
                folder_path=str(self.persist_dir),
                embeddings=get_embeddings(),
                allow_dangerous_deserialization=True,
            )

        logger.info("Creating new FAISS index", path=str(self.index_path))
        return FAISS.from_texts(texts=[], embedding=get_embeddings())

    def add_documents(self, documents: Iterable[Document]) -> List[str]:
        docs = list(documents)
        if not docs:
            return []
        self.store.add_documents(docs)
        self.store.save_local(str(self.persist_dir))
        return [doc.metadata.get("chunk_id", "") for doc in docs]

    def similarity_search(self, query: str, k: int) -> List[Document]:
        return self.store.similarity_search(query, k=k)

    def as_retriever(self, search_kwargs: Optional[dict] = None):
        return self.store.as_retriever(search_kwargs=search_kwargs)


def get_vector_store() -> VectorStoreAdapter:
    """Return the configured vector store adapter."""

    settings = get_settings()
    if settings.vector_backend == "supabase":
        if not settings.supabase_url or not settings.supabase_service_role_key:
            raise ValueError(
                "Supabase credentials missing. Set SUPABASE_URL and SUPABASE_SERVICE_ROLE_KEY"
            )
        client = create_client(
            settings.supabase_url, settings.supabase_service_role_key
        )
        return SupabaseAdapter(client)

    return FaissAdapter()


