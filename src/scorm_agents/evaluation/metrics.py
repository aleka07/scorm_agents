"""Standard Information Retrieval metrics for evaluation.

All functions are pure — no I/O, no imports beyond ``math``.

Conventions:
- ``retrieved`` is an ordered list of chunk IDs returned by retrieval,
  ranked by relevance (best first).
- ``relevant`` is the ground-truth set of chunk IDs that are truly relevant.
- ``k`` controls how many of the top-ranked retrieved items are considered.
- Binary relevance is used throughout: a chunk is either relevant (1) or not (0).
"""

from __future__ import annotations

import math


def precision_at_k(retrieved: list[str], relevant: set[str], k: int) -> float:
    """Fraction of the top-k retrieved items that are relevant.

    P@k = |relevant ∩ retrieved[:k]| / k

    Returns 0.0 when k ≤ 0 or relevant is empty.
    """
    if k <= 0 or not relevant:
        return 0.0
    top_k = retrieved[:k]
    hits = sum(1 for doc_id in top_k if doc_id in relevant)
    return hits / k


def recall_at_k(retrieved: list[str], relevant: set[str], k: int) -> float:
    """Fraction of relevant items found in the top-k retrieved results.

    R@k = |relevant ∩ retrieved[:k]| / |relevant|

    Returns 0.0 when k ≤ 0 or relevant is empty.
    """
    if k <= 0 or not relevant:
        return 0.0
    top_k = retrieved[:k]
    hits = sum(1 for doc_id in top_k if doc_id in relevant)
    return hits / len(relevant)


def mrr(retrieved: list[str], relevant: set[str]) -> float:
    """Mean Reciprocal Rank — reciprocal of the rank of the first relevant item.

    MRR = 1 / rank_of_first_relevant

    Returns 0.0 if no relevant items appear in retrieved.
    """
    if not relevant:
        return 0.0
    for rank, doc_id in enumerate(retrieved, start=1):
        if doc_id in relevant:
            return 1.0 / rank
    return 0.0


def ndcg_at_k(retrieved: list[str], relevant: set[str], k: int) -> float:
    """Normalized Discounted Cumulative Gain at k (binary relevance).

    DCG@k  = Σ_{i=1}^{k} rel_i / log₂(i + 1)
    IDCG@k = Σ_{i=1}^{min(k, |relevant|)} 1 / log₂(i + 1)
    NDCG@k = DCG@k / IDCG@k

    Returns 0.0 when k ≤ 0, relevant is empty, or DCG is 0.
    """
    if k <= 0 or not relevant:
        return 0.0

    # Actual DCG
    dcg = 0.0
    for i, doc_id in enumerate(retrieved[:k], start=1):
        if doc_id in relevant:
            dcg += 1.0 / math.log2(i + 1)

    if dcg == 0.0:
        return 0.0

    # Ideal DCG — best possible ranking puts all relevant items first
    ideal_hits = min(k, len(relevant))
    idcg = sum(1.0 / math.log2(i + 1) for i in range(1, ideal_hits + 1))

    return dcg / idcg
