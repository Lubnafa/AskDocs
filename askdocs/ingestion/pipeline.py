"""Document ingestion pipeline."""

from __future__ import annotations

import hashlib
import mimetypes
from dataclasses import dataclass
from pathlib import Path
from typing import Dict, Iterable, List, Optional

from langchain.schema import Document
from sqlalchemy import update
from sqlalchemy.ext.asyncio import AsyncSession
from tenacity import RetryError, retry, stop_after_attempt, wait_exponential

from askdocs.ingestion.chunking import chunk_text
from askdocs.ingestion.parsers import parse_ehr_json, parse_pdf, parse_text
from askdocs.retrieval.vector_store import VectorStoreAdapter, get_vector_store
from askdocs.utils.circuit_breaker import CircuitBreaker
from askdocs.utils.instrumentation import track_latency
from askdocs.utils.logging import get_logger
from askdocs.utils.models import DocumentChunk, DocumentRecord, IngestionStatus


logger = get_logger(__name__)


class UnsupportedDocumentError(Exception):
    """Raised when an unsupported MIME type is encountered."""


@dataclass
class IngestionResult:
    document_id: str
    chunk_ids: List[str]


class DocumentIngestionPipeline:
    """Pipeline responsible for parsing, chunking, and embedding documents."""

    def __init__(self, vector_store: Optional[VectorStoreAdapter] = None):
        self.vector_store = vector_store or get_vector_store()
        self.circuit_breaker = CircuitBreaker()

    async def ingest(
        self,
        path: Path,
        source: str,
        metadata: Optional[Dict[str, str]],
        session: AsyncSession,
        chunk_size: int = 1000,
        chunk_overlap: int = 200,
    ) -> IngestionResult:
        """Ingest a document into the system."""

        with track_latency("ingest_document", {"source": source}):
            text = self._parse_document(path)
            checksum = self._compute_checksum(path)

            doc_record = DocumentRecord(
                source=source,
                file_name=path.name,
                checksum=checksum,
                status=IngestionStatus.EMBEDDING.value,
                extra_metadata=metadata or {},
            )

            session.add(doc_record)
            await session.flush()

            chunks = chunk_text(
                text, chunk_size=chunk_size, chunk_overlap=chunk_overlap
            )

            chunk_docs: List[Document] = []
            chunk_ids: List[str] = []

            for idx, chunk in enumerate(chunks):
                chunk_id = f"{doc_record.id}:{idx}"
                chunk_ids.append(chunk_id)
                session.add(
                    DocumentChunk(
                        document_id=doc_record.id,
                        chunk_id=chunk_id,
                        text=chunk,
                        extra_metadata=metadata or {},
                    )
                )
                chunk_docs.append(
                    Document(
                        page_content=chunk,
                        metadata={
                            "doc_id": str(doc_record.id),
                            "chunk_id": chunk_id,
                            "source": source,
                            **(metadata or {}),
                        },
                    )
                )

        logger.info(
            "Embedding document",
            doc_id=str(doc_record.id),
            chunks=len(chunk_docs),
        )

        try:
            self._persist_chunks(chunk_docs)
        except RetryError as exc:
            await session.execute(
                update(DocumentRecord)
                .where(DocumentRecord.id == doc_record.id)
                .values(status=IngestionStatus.FAILED.value)
            )
            await session.commit()
            raise exc

        await session.execute(
            update(DocumentRecord)
            .where(DocumentRecord.id == doc_record.id)
            .values(status=IngestionStatus.COMPLETE.value)
        )

        await session.commit()

        return IngestionResult(document_id=str(doc_record.id), chunk_ids=chunk_ids)

    @retry(wait=wait_exponential(multiplier=1, min=1, max=10), stop=stop_after_attempt(5))
    def _persist_chunks(self, chunks: List[Document]) -> None:
        if not chunks:
            return

        if not self.circuit_breaker.allow():
            raise RuntimeError("Vector store circuit breaker is open")

        try:
            self.vector_store.add_documents(chunks)
        except Exception:
            self.circuit_breaker.record_failure()
            raise
        else:
            self.circuit_breaker.record_success()

    def _parse_document(self, path: Path) -> str:
        mime, _ = mimetypes.guess_type(path.name)
        suffix = path.suffix.lower()

        if mime == "application/pdf" or suffix == ".pdf":
            return parse_pdf(path)
        if mime == "text/plain" or suffix in {".txt", ".md"}:
            return parse_text(path)
        if suffix in {".json", ".ehr.json"}:
            return parse_ehr_json(path)

        raise UnsupportedDocumentError(f"Unsupported document type: {suffix}")

    def _compute_checksum(self, path: Path) -> str:
        data = path.read_bytes()
        return hashlib.sha256(data).hexdigest()


