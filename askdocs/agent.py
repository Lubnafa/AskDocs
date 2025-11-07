"""Medical documentation agent definition."""

from __future__ import annotations

import asyncio
from dataclasses import asdict
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict

from google.adk.agents.llm_agent import Agent
from google.adk.tools import Tool

from askdocs.evaluation.runner import EvaluationRunner
from askdocs.ingestion.pipeline import DocumentIngestionPipeline
from askdocs.retrieval.rag_chain import build_rag_chain
from askdocs.retrieval.vector_store import get_vector_store
from askdocs.utils.database import get_session_factory
from askdocs.utils.instrumentation import track_latency
from askdocs.utils.logging import configure_logging, get_logger
from askdocs.utils.settings import get_settings


configure_logging()
logger = get_logger(__name__)
settings = get_settings()
vector_store = get_vector_store()
pipeline = DocumentIngestionPipeline(vector_store=vector_store)


def _run_async(coroutine):
    loop = asyncio.new_event_loop()
    try:
        asyncio.set_event_loop(loop)
        return loop.run_until_complete(coroutine)
    finally:
        asyncio.set_event_loop(None)
        loop.close()


def ingest_document(payload: Dict[str, Any]) -> Dict[str, Any]:
    """Tool entrypoint for document ingestion."""

    path = Path(payload["path"])
    source = payload.get("source", "upload")
    metadata = payload.get("metadata", {})

    async def _ingest():
        session_factory = get_session_factory()
        async with session_factory() as session:  # type: ignore[call-arg]
            result = await pipeline.ingest(
                path=path,
                source=source,
                metadata=metadata,
                session=session,
                chunk_size=payload.get("chunk_size", 1000),
                chunk_overlap=payload.get("chunk_overlap", 200),
            )
            return asdict(result)

    logger.info("Ingesting document", path=str(path))
    return _run_async(_ingest())


def query_documents(payload: Dict[str, Any]) -> Dict[str, Any]:
    """Tool entrypoint for querying documents."""

    question = payload["question"]
    chain = build_rag_chain(vector_store)
    logger.info("Querying documents", question=question)
    with track_latency("agent_query"):
        result = chain({"query": question})
    sources = [doc.metadata for doc in result.get("source_documents", [])]
    return {
        "answer": result.get("result"),
        "sources": sources,
    }


def evaluate_session(payload: Dict[str, Any]) -> Dict[str, Any]:
    """Evaluate agent responses for a session."""

    session_id = payload["session_id"]
    references = payload.get("references", [])
    predictions = payload.get("predictions", [])
    latencies = payload.get("latencies", [])

    async def _evaluate():
        session_factory = get_session_factory()
        async with session_factory() as session:  # type: ignore[call-arg]
            runner = EvaluationRunner(session)
            result = await runner.evaluate(
                session_id=session_id,
                references=references,
                predictions=predictions,
                latencies_ms=latencies,
            )
            return result.to_dict()

    return _run_async(_evaluate())


def get_current_time(_: dict) -> str:
    """Return the current UTC time in ISO 8601 format."""

    return datetime.now(timezone.utc).isoformat()


root_agent = Agent(
    model=settings.gemini_model,
    name="medical_doc_agent",
    description="Agentic medical documentation assistant",
    instruction="Answer user questions using retrieved clinical context",
    tools=[
        Tool(
            name="ingest_document",
            description="Ingest a document by providing a file path and metadata",
            function=ingest_document,
        ),
        Tool(
            name="query_documents",
            description="Ask a medical question that requires retrieval-augmented generation",
            function=query_documents,
        ),
        Tool(
            name="evaluate_session",
            description="Compute evaluation metrics for a session",
            function=evaluate_session,
        ),
        Tool(
            name="get_current_time",
            description="Return the current UTC timestamp in ISO 8601 format.",
            function=get_current_time,
        ),
    ],
)

