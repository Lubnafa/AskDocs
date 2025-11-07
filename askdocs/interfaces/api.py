"""FastAPI router definitions for AskDocs."""

from __future__ import annotations

import json
import tempfile
from dataclasses import asdict
from pathlib import Path
from typing import Any, Dict, Optional

from fastapi import APIRouter, BackgroundTasks, Depends, HTTPException, UploadFile
from fastapi.responses import JSONResponse
from pydantic import BaseModel, Field
from sqlalchemy.ext.asyncio import AsyncSession

from askdocs.evaluation.runner import EvaluationRunner
from askdocs.ingestion.pipeline import DocumentIngestionPipeline
from askdocs.retrieval.rag_chain import build_rag_chain
from askdocs.retrieval.vector_store import get_vector_store
from askdocs.utils.database import get_session
from askdocs.utils.instrumentation import track_latency
from askdocs.utils.logging import get_logger


logger = get_logger(__name__)
router = APIRouter()

vector_store = get_vector_store()
pipeline = DocumentIngestionPipeline(vector_store=vector_store)
rag_chain = build_rag_chain(vector_store)


class QueryRequest(BaseModel):
    question: str = Field(..., description="User medical question")


class EvaluateRequest(BaseModel):
    session_id: str
    references: list[str]
    predictions: list[str]
    latencies: list[float] = Field(default_factory=list)


@router.post("/upload")
async def upload_document(
    file: UploadFile,
    background_tasks: BackgroundTasks,
    session: AsyncSession = Depends(get_session),
    metadata: Optional[str] = None,
):
    """Upload and ingest a document."""

    suffix = Path(file.filename).suffix
    if suffix not in {".pdf", ".txt", ".json", ".md"}:
        raise HTTPException(status_code=400, detail="Unsupported file type")

    temp_dir = Path(tempfile.mkdtemp(prefix="askdocs_"))
    temp_path = temp_dir / file.filename
    content = await file.read()
    temp_path.write_bytes(content)

    metadata_dict: Dict[str, Any] = {}
    if metadata:
        try:
            metadata_dict = json.loads(metadata)
        except json.JSONDecodeError as exc:
            raise HTTPException(status_code=400, detail="Invalid metadata JSON") from exc

    result = await pipeline.ingest(
        path=temp_path,
        source="upload",
        metadata=metadata_dict,
        session=session,
    )
    background_tasks.add_task(_cleanup_path, temp_dir)
    return JSONResponse(content=asdict(result))


def _cleanup_path(path: Path) -> None:
    try:
        for child in path.iterdir():
            child.unlink(missing_ok=True)
        path.rmdir()
    except FileNotFoundError:
        return


@router.post("/query")
async def query_documents(request: QueryRequest):
    logger.info("Received query", question=request.question)
    with track_latency("query_documents"):
        result = rag_chain({"query": request.question})
    return {
        "answer": result.get("result"),
        "sources": [doc.metadata for doc in result.get("source_documents", [])],
    }


@router.post("/evaluate")
async def evaluate(request: EvaluateRequest, session: AsyncSession = Depends(get_session)):
    runner = EvaluationRunner(session)
    result = await runner.evaluate(
        session_id=request.session_id,
        references=request.references,
        predictions=request.predictions,
        latencies_ms=request.latencies,
    )
    return result.to_dict()


