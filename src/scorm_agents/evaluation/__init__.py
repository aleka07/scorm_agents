"""Retrieval quality evaluation package.

Provides IR metrics (Precision@k, Recall@k, MRR, NDCG@k), an evaluation
harness for running retrieval evaluation against ChromaDB, baseline
measurement tools, and golden dataset management.
"""

from scorm_agents.evaluation.harness import (
    EvaluationHarness,
    EvaluationResult,
    QueryResult,
)
from scorm_agents.evaluation.metrics import (
    mrr,
    ndcg_at_k,
    precision_at_k,
    recall_at_k,
)

__all__ = [
    "EvaluationHarness",
    "EvaluationResult",
    "QueryResult",
    "mrr",
    "ndcg_at_k",
    "precision_at_k",
    "recall_at_k",
]
