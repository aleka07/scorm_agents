"""Tests for retrieval quality evaluation metrics and harness.

Unit tests (no infrastructure needed):
    uv run pytest tests/test_retrieval_evaluation.py -v -k "not evaluation" --tb=short

Integration tests (require live ChromaDB + embedding service):
    uv run pytest tests/test_retrieval_evaluation.py -v -m evaluation --tb=short
"""

from __future__ import annotations

import json
from pathlib import Path

import pytest

from scorm_agents.evaluation.metrics import (
    mrr,
    ndcg_at_k,
    precision_at_k,
    recall_at_k,
)

FIXTURES_DIR = Path(__file__).parent / "fixtures"
GOLDEN_DATASET_PATH = FIXTURES_DIR / "golden_dataset.json"


# ──────────────────────────────────────────────────────────────────────
# Unit tests — pure metric functions, no infra required
# ──────────────────────────────────────────────────────────────────────


class TestPrecisionAtK:
    def test_basic(self):
        retrieved = ["a", "b", "c", "d", "e"]
        relevant = {"a", "c", "f"}
        assert precision_at_k(retrieved, relevant, 5) == pytest.approx(0.4)

    def test_perfect(self):
        retrieved = ["a", "b", "c"]
        relevant = {"a", "b", "c"}
        assert precision_at_k(retrieved, relevant, 3) == pytest.approx(1.0)

    def test_no_hits(self):
        retrieved = ["x", "y", "z"]
        relevant = {"a", "b"}
        assert precision_at_k(retrieved, relevant, 3) == pytest.approx(0.0)

    def test_k_larger_than_retrieved(self):
        retrieved = ["a", "b"]
        relevant = {"a"}
        # P@5 with only 2 retrieved: 1/5 = 0.2
        assert precision_at_k(retrieved, relevant, 5) == pytest.approx(0.2)


class TestRecallAtK:
    def test_basic(self):
        retrieved = ["a", "b", "c", "d", "e"]
        relevant = {"a", "c", "f"}
        assert recall_at_k(retrieved, relevant, 5) == pytest.approx(2 / 3)

    def test_perfect(self):
        retrieved = ["a", "b", "c"]
        relevant = {"a", "b"}
        assert recall_at_k(retrieved, relevant, 3) == pytest.approx(1.0)

    def test_partial(self):
        retrieved = ["a", "x", "y"]
        relevant = {"a", "b", "c", "d"}
        assert recall_at_k(retrieved, relevant, 3) == pytest.approx(0.25)


class TestMRR:
    def test_first_position(self):
        retrieved = ["a", "b", "c"]
        relevant = {"a"}
        assert mrr(retrieved, relevant) == pytest.approx(1.0)

    def test_second_position(self):
        retrieved = ["x", "a", "c"]
        relevant = {"a", "c"}
        assert mrr(retrieved, relevant) == pytest.approx(0.5)

    def test_no_relevant(self):
        retrieved = ["x", "y", "z"]
        relevant = {"a"}
        assert mrr(retrieved, relevant) == pytest.approx(0.0)


class TestNDCGAtK:
    def test_basic(self):
        retrieved = ["a", "b", "c", "d", "e"]
        relevant = {"a", "c"}
        result = ndcg_at_k(retrieved, relevant, 5)
        assert 0.0 < result <= 1.0

    def test_perfect_ranking(self):
        # All relevant items at top positions → NDCG = 1.0
        retrieved = ["a", "b", "x", "y"]
        relevant = {"a", "b"}
        assert ndcg_at_k(retrieved, relevant, 4) == pytest.approx(1.0)

    def test_no_hits(self):
        retrieved = ["x", "y", "z"]
        relevant = {"a", "b"}
        assert ndcg_at_k(retrieved, relevant, 3) == pytest.approx(0.0)


class TestEdgeCases:
    def test_k_zero(self):
        retrieved = ["a", "b"]
        relevant = {"a"}
        assert precision_at_k(retrieved, relevant, 0) == 0.0
        assert recall_at_k(retrieved, relevant, 0) == 0.0
        assert ndcg_at_k(retrieved, relevant, 0) == 0.0

    def test_empty_relevant(self):
        retrieved = ["a", "b"]
        assert precision_at_k(retrieved, set(), 5) == 0.0
        assert recall_at_k(retrieved, set(), 5) == 0.0
        assert mrr(retrieved, set()) == 0.0
        assert ndcg_at_k(retrieved, set(), 5) == 0.0

    def test_empty_retrieved(self):
        relevant = {"a", "b"}
        assert precision_at_k([], relevant, 5) == 0.0
        assert recall_at_k([], relevant, 5) == 0.0
        assert mrr([], relevant) == 0.0
        assert ndcg_at_k([], relevant, 5) == 0.0


# ──────────────────────────────────────────────────────────────────────
# Integration tests — require live ChromaDB + embedding service
# ──────────────────────────────────────────────────────────────────────


@pytest.fixture
def golden_dataset():
    """Load golden dataset from fixtures."""
    with open(GOLDEN_DATASET_PATH) as f:
        return json.load(f)


@pytest.fixture
def evaluation_harness():
    """Create EvaluationHarness, skip if infra unavailable."""
    from scorm_agents.config import get_settings
    from scorm_agents.evaluation.harness import EvaluationHarness

    settings = get_settings()

    try:
        harness = EvaluationHarness(settings)
    except Exception as exc:
        pytest.skip(f"Cannot create EvaluationHarness: {exc}")

    # Check ChromaDB has data
    if harness.store.count() == 0:
        pytest.skip("ChromaDB is empty — ingest documents first")

    # Quick embedding connectivity check
    import asyncio

    try:
        asyncio.get_event_loop().run_until_complete(
            harness.retrieve("test connectivity", k=1)
        )
    except Exception as exc:
        pytest.skip(f"Embedding service unavailable: {exc}")

    return harness


@pytest.mark.evaluation
@pytest.mark.asyncio
async def test_retrieval_returns_results(golden_dataset, evaluation_harness):
    """Single query from golden dataset should return non-empty results."""
    first_query = golden_dataset["queries"][0]
    retrieved = await evaluation_harness.retrieve(first_query["query"], k=10)
    assert isinstance(retrieved, list)
    assert len(retrieved) > 0, "Retrieval returned no results"


@pytest.mark.evaluation
@pytest.mark.asyncio
async def test_evaluation_harness_runs(evaluation_harness):
    """Full evaluation run on golden dataset with k=[5, 10, 15]."""
    result = await evaluation_harness.evaluate(
        dataset_path=GOLDEN_DATASET_PATH,
        k_values=[5, 10, 15],
    )

    # Per-query results exist
    assert len(result.per_query) > 0, "No per-query results"

    # Aggregate metrics exist for all metric types × k values
    expected_metrics = {"precision", "recall", "ndcg", "mrr"}
    assert expected_metrics.issubset(
        set(result.aggregate.keys())
    ), f"Missing metrics: {expected_metrics - set(result.aggregate.keys())}"

    # Check all values are valid (in [0.0, 1.0], no NaN)
    import math

    for metric_name, k_values in result.aggregate.items():
        for k_label, value in k_values.items():
            assert not math.isnan(value), f"{metric_name}{k_label} is NaN"
            assert (
                0.0 <= value <= 1.0
            ), f"{metric_name}{k_label}={value} out of [0,1]"

    # Print summary table
    print("\n" + "=" * 60)
    print("  RETRIEVAL EVALUATION RESULTS")
    print("=" * 60)

    # Header
    k_labels = sorted(
        [k for k in result.aggregate.get("precision", {}).keys()],
        key=lambda x: int(x.replace("@", "")) if x.startswith("@") else 0,
    )
    header = f"{'Metric':<12}" + "".join(f"{k:>10}" for k in k_labels)
    print(header)
    print("-" * len(header))

    for metric_name in ["precision", "recall", "ndcg", "mrr"]:
        values = result.aggregate.get(metric_name, {})
        if metric_name == "mrr":
            # MRR doesn't have @k variants
            mrr_val = values.get("@all", 0.0)
            row = f"{metric_name:<12}" + f"{mrr_val:>10.4f}" + " " * 10 * (
                len(k_labels) - 1
            )
        else:
            row = f"{metric_name:<12}" + "".join(
                f"{values.get(k, 0.0):>10.4f}" for k in k_labels
            )
        print(row)

    print("=" * 60)
    print(f"  Queries: {result.metadata.get('num_queries', '?')}")
    print(f"  Dataset: v{result.metadata.get('dataset_version', '?')}")
    print("=" * 60 + "\n")
