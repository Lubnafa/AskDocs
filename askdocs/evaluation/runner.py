"""Evaluation loop for AskDocs responses."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime
from typing import List

from sqlalchemy.ext.asyncio import AsyncSession

from askdocs.evaluation.metrics import (
    compute_bleu,
    compute_rouge,
    compute_semantic_similarity,
)
from askdocs.utils.logging import get_logger


logger = get_logger(__name__)


@dataclass
class EvaluationResult:
    session_id: str
    bleu: float
    rouge: float
    semantic_similarity: float
    latency_ms: float
    created_at: datetime

    def to_dict(self) -> dict:
        data = {
            "session_id": self.session_id,
            "bleu": self.bleu,
            "rouge": self.rouge,
            "semantic_similarity": self.semantic_similarity,
            "latency_ms": self.latency_ms,
            "created_at": self.created_at.isoformat(),
        }
        return data


class EvaluationRunner:
    """Handle evaluation of model responses."""

    def __init__(self, session: AsyncSession):
        self.session = session

    async def evaluate(
        self,
        session_id: str,
        references: List[str],
        predictions: List[str],
        latencies_ms: List[float],
    ) -> EvaluationResult:
        bleu = compute_bleu(references, predictions)
        rouge = compute_rouge(references, predictions)
        semantic = compute_semantic_similarity(references, predictions)
        latency = sum(latencies_ms) / max(len(latencies_ms), 1)

        result = EvaluationResult(
            session_id=session_id,
            bleu=bleu,
            rouge=rouge,
            semantic_similarity=semantic,
            latency_ms=latency,
            created_at=datetime.utcnow(),
        )

        logger.info("Evaluation complete", session_id=session_id, result=result)

        # TODO: persist to database tables (sessions/responses)
        return result


