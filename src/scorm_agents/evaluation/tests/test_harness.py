"""Unit tests for EvaluationHarness (mock-based, no ChromaDB needed).

Run:
    uv run pytest src/scorm_agents/evaluation/tests/test_harness.py -v
"""

from __future__ import annotations

from unittest.mock import AsyncMock, MagicMock, patch

import pytest

from scorm_agents.evaluation.harness import (
    EvaluationHarness,
    EvaluationResult,
    QueryResult,
)


# ─── Fixtures ─────────────────────────────────────────────────────────


MOCK_GOLDEN = {
    "version": "1.0",
    "queries": [
        {
            "query_id": "q001",
            "query": "What is SCORM?",
            "relevant_chunk_ids": ["chunk_1", "chunk_3"],
            "doc_scope": "doc_a",
        },
        {
            "query_id": "q002",
            "query": "How does LMS tracking work?",
            "relevant_chunk_ids": ["chunk_5"],
            "doc_scope": "doc_b",
        },
    ],
}


def _make_harness() -> EvaluationHarness:
    """Create harness with mocked dependencies."""
    mock_settings = MagicMock()
    with (
        patch("scorm_agents.evaluation.harness.VectorStore"),
        patch("scorm_agents.evaluation.harness.create_embeddings"),
    ):
        harness = EvaluationHarness(mock_settings)
    return harness


# ─── Tests ────────────────────────────────────────────────────────────


class TestAggregateMetrics:
    """Test the static _aggregate_metrics method."""

    def test_single_query(self) -> None:
        qr = QueryResult(
            query_id="q1",
            query="test",
            retrieved_ids=["a"],
            relevant_ids=["a"],
            metrics={"precision": {"@5": 0.8}, "mrr": {"@all": 1.0}},
        )
        agg = EvaluationHarness._aggregate_metrics([qr])
        assert agg["precision"]["@5"] == pytest.approx(0.8)
        assert agg["mrr"]["@all"] == pytest.approx(1.0)

    def test_multiple_queries(self) -> None:
        qr1 = QueryResult(
            query_id="q1", query="t1",
            retrieved_ids=[], relevant_ids=[],
            metrics={"precision": {"@5": 0.8, "@10": 0.6}},
        )
        qr2 = QueryResult(
            query_id="q2", query="t2",
            retrieved_ids=[], relevant_ids=[],
            metrics={"precision": {"@5": 0.4, "@10": 0.2}},
        )
        agg = EvaluationHarness._aggregate_metrics([qr1, qr2])
        assert agg["precision"]["@5"] == pytest.approx(0.6)
        assert agg["precision"]["@10"] == pytest.approx(0.4)

    def test_empty_list(self) -> None:
        assert EvaluationHarness._aggregate_metrics([]) == {}


class TestEvaluateDocScope:
    """Test that doc_scope is correctly handled."""

    @pytest.mark.asyncio
    async def test_corpus_wide_by_default(self, tmp_path) -> None:
        """Default evaluation should NOT pass doc_scope to retrieve."""
        import json

        dataset_path = tmp_path / "dataset.json"
        dataset_path.write_text(json.dumps(MOCK_GOLDEN))

        harness = _make_harness()
        harness.store.count = MagicMock(return_value=100)

        # Mock retrieve to track calls
        harness.retrieve = AsyncMock(return_value=["chunk_1", "chunk_2", "chunk_3"])

        result = await harness.evaluate(dataset_path, k_values=[5])

        # Check retrieve was called WITHOUT doc_scope
        for call in harness.retrieve.call_args_list:
            assert call.kwargs.get("doc_scope") is None

        assert result.metadata["use_doc_scope"] is False

    @pytest.mark.asyncio
    async def test_doc_scope_when_enabled(self, tmp_path) -> None:
        """With use_doc_scope=True, doc_scope should be passed."""
        import json

        dataset_path = tmp_path / "dataset.json"
        dataset_path.write_text(json.dumps(MOCK_GOLDEN))

        harness = _make_harness()
        harness.store.count = MagicMock(return_value=100)
        harness.retrieve = AsyncMock(return_value=["chunk_1", "chunk_2"])

        result = await harness.evaluate(
            dataset_path, k_values=[5], use_doc_scope=True,
        )

        # First call should have doc_scope="doc_a"
        first_call = harness.retrieve.call_args_list[0]
        assert first_call.kwargs.get("doc_scope") == "doc_a"

        assert result.metadata["use_doc_scope"] is True

    @pytest.mark.asyncio
    async def test_metrics_computed_correctly(self, tmp_path) -> None:
        """Metrics should be correct for known retrieved/relevant sets."""
        import json

        dataset_path = tmp_path / "dataset.json"
        single_query = {
            "version": "1.0",
            "queries": [{
                "query_id": "q001",
                "query": "test",
                "relevant_chunk_ids": ["a", "c"],
            }],
        }
        dataset_path.write_text(json.dumps(single_query))

        harness = _make_harness()
        harness.store.count = MagicMock(return_value=100)
        # Return 5 IDs, 2 of which are relevant (a at pos 1, c at pos 3)
        harness.retrieve = AsyncMock(return_value=["a", "b", "c", "d", "e"])

        result = await harness.evaluate(dataset_path, k_values=[5])
        q = result.per_query[0]

        # P@5 = 2/5 = 0.4
        assert q.metrics["precision"]["@5"] == pytest.approx(0.4)
        # R@5 = 2/2 = 1.0
        assert q.metrics["recall"]["@5"] == pytest.approx(1.0)
        # MRR = 1.0 (first relevant at position 1)
        assert q.metrics["mrr"]["@all"] == pytest.approx(1.0)
