"""Unit tests for IR metrics (no infrastructure needed).

Run:
    uv run pytest src/scorm_agents/evaluation/tests/test_metrics.py -v
"""

from __future__ import annotations

import pytest

from scorm_agents.evaluation.metrics import (
    mrr,
    ndcg_at_k,
    precision_at_k,
    recall_at_k,
)


# ─── Precision@k ─────────────────────────────────────────────────────


class TestPrecisionAtK:
    def test_basic(self) -> None:
        retrieved = ["a", "b", "c", "d", "e"]
        relevant = {"a", "c"}
        assert precision_at_k(retrieved, relevant, 5) == pytest.approx(0.4)

    def test_perfect(self) -> None:
        retrieved = ["a", "b", "c"]
        relevant = {"a", "b", "c"}
        assert precision_at_k(retrieved, relevant, 3) == pytest.approx(1.0)

    def test_no_hits(self) -> None:
        retrieved = ["x", "y", "z"]
        relevant = {"a", "b"}
        assert precision_at_k(retrieved, relevant, 3) == pytest.approx(0.0)

    def test_k_larger_than_retrieved(self) -> None:
        retrieved = ["a", "b"]
        relevant = {"a", "b"}
        # Only 2 retrieved but k=5: P@5 = 2/5 = 0.4
        assert precision_at_k(retrieved, relevant, 5) == pytest.approx(0.4)

    def test_k_zero(self) -> None:
        assert precision_at_k(["a"], {"a"}, 0) == 0.0

    def test_empty_relevant(self) -> None:
        assert precision_at_k(["a", "b"], set(), 5) == 0.0


# ─── Recall@k ────────────────────────────────────────────────────────


class TestRecallAtK:
    def test_basic(self) -> None:
        retrieved = ["a", "b", "c", "d", "e"]
        relevant = {"a", "c", "f"}
        assert recall_at_k(retrieved, relevant, 5) == pytest.approx(2 / 3)

    def test_perfect(self) -> None:
        retrieved = ["a", "b", "c"]
        relevant = {"a", "c"}
        assert recall_at_k(retrieved, relevant, 3) == pytest.approx(1.0)

    def test_partial(self) -> None:
        retrieved = ["a", "b", "c"]
        relevant = {"a", "d", "e", "f"}
        assert recall_at_k(retrieved, relevant, 3) == pytest.approx(0.25)

    def test_empty_relevant(self) -> None:
        assert recall_at_k(["a"], set(), 5) == 0.0

    def test_empty_retrieved(self) -> None:
        assert recall_at_k([], {"a", "b"}, 5) == pytest.approx(0.0)


# ─── MRR ──────────────────────────────────────────────────────────────


class TestMRR:
    def test_first_position(self) -> None:
        retrieved = ["a", "b", "c"]
        relevant = {"a"}
        assert mrr(retrieved, relevant) == pytest.approx(1.0)

    def test_second_position(self) -> None:
        retrieved = ["x", "a", "c"]
        relevant = {"a"}
        assert mrr(retrieved, relevant) == pytest.approx(0.5)

    def test_no_relevant(self) -> None:
        retrieved = ["x", "y", "z"]
        relevant = {"a"}
        assert mrr(retrieved, relevant) == pytest.approx(0.0)

    def test_empty_relevant(self) -> None:
        assert mrr(["a", "b"], set()) == 0.0


# ─── NDCG@k ──────────────────────────────────────────────────────────


class TestNDCGAtK:
    def test_basic(self) -> None:
        retrieved = ["a", "x", "b", "y", "c"]
        relevant = {"a", "b", "c"}
        val = ndcg_at_k(retrieved, relevant, 5)
        assert 0.0 < val < 1.0

    def test_perfect_ranking(self) -> None:
        retrieved = ["a", "b", "c", "x", "y"]
        relevant = {"a", "b", "c"}
        assert ndcg_at_k(retrieved, relevant, 5) == pytest.approx(1.0)

    def test_no_hits(self) -> None:
        retrieved = ["x", "y", "z"]
        relevant = {"a", "b"}
        assert ndcg_at_k(retrieved, relevant, 3) == pytest.approx(0.0)

    def test_k_zero(self) -> None:
        assert ndcg_at_k(["a"], {"a"}, 0) == 0.0

    def test_empty_relevant(self) -> None:
        assert ndcg_at_k(["a", "b"], set(), 5) == 0.0

    def test_single_relevant_first(self) -> None:
        # Single relevant item at position 1: DCG = IDCG = 1/log2(2)
        assert ndcg_at_k(["a", "x", "y"], {"a"}, 3) == pytest.approx(1.0)

    def test_single_relevant_last(self) -> None:
        # Single relevant at position 3: DCG = 1/log2(4), IDCG = 1/log2(2)
        val = ndcg_at_k(["x", "y", "a"], {"a"}, 3)
        assert 0.0 < val < 1.0
