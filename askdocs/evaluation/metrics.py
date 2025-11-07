"""Evaluation utilities for AI responses."""

from __future__ import annotations

from typing import List

import evaluate
from sentence_transformers import SentenceTransformer, util


bleu = evaluate.load("bleu")
rouge = evaluate.load("rouge")
semantic_model = SentenceTransformer("sentence-transformers/all-mpnet-base-v2")


def compute_bleu(references: List[str], predictions: List[str]) -> float:
    """Compute BLEU score for the provided predictions."""

    result = bleu.compute(predictions=predictions, references=[[ref] for ref in references])
    return float(result["bleu"])


def compute_rouge(references: List[str], predictions: List[str]) -> float:
    """Compute ROUGE-L score."""

    result = rouge.compute(predictions=predictions, references=references)
    return float(result["rougeL"])


def compute_semantic_similarity(references: List[str], predictions: List[str]) -> float:
    """Compute mean cosine similarity between reference and prediction embeddings."""

    ref_embeddings = semantic_model.encode(references, convert_to_tensor=True)
    pred_embeddings = semantic_model.encode(predictions, convert_to_tensor=True)
    scores = util.cos_sim(pred_embeddings, ref_embeddings)
    return float(scores.diag().mean().item())


