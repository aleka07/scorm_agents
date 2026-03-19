"""Unit tests for baseline report generation.

Tests the pure report-generation functions from run_baseline.py
without requiring live ChromaDB or embedding service.
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

import pytest

# Ensure scripts/ is importable
sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "scripts"))
sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))

from scorm_agents.evaluation.harness import EvaluationResult, QueryResult

from run_baseline import (  # type: ignore[import-untyped]  # noqa: E402
    build_config_snapshot,
    generate_json_report,
    generate_markdown_report,
)


# ---------------------------------------------------------------------------
# Fixtures
# ---------------------------------------------------------------------------

def _make_mock_result() -> EvaluationResult:
    """Create a mock EvaluationResult with known values."""
    qr1 = QueryResult(
        query_id="q001",
        query="What is SCORM?",
        retrieved_ids=["chunk_1", "chunk_2", "chunk_3", "chunk_4", "chunk_5"],
        relevant_ids=["chunk_1", "chunk_3", "chunk_7"],
        metrics={
            "precision": {"@5": 0.4, "@10": 0.3, "@15": 0.2},
            "recall": {"@5": 0.6667, "@10": 0.6667, "@15": 0.6667},
            "ndcg": {"@5": 0.5, "@10": 0.4, "@15": 0.35},
            "mrr": {"@all": 1.0},
        },
    )
    qr2 = QueryResult(
        query_id="q002",
        query="What is an LMS?",
        retrieved_ids=["chunk_10", "chunk_11", "chunk_12", "chunk_13", "chunk_14"],
        relevant_ids=["chunk_10", "chunk_12"],
        metrics={
            "precision": {"@5": 0.4, "@10": 0.2, "@15": 0.1333},
            "recall": {"@5": 1.0, "@10": 1.0, "@15": 1.0},
            "ndcg": {"@5": 0.8, "@10": 0.7, "@15": 0.65},
            "mrr": {"@all": 1.0},
        },
    )
    return EvaluationResult(
        per_query=[qr1, qr2],
        aggregate={
            "precision": {"@5": 0.4, "@10": 0.25, "@15": 0.1667},
            "recall": {"@5": 0.8333, "@10": 0.8333, "@15": 0.8333},
            "ndcg": {"@5": 0.65, "@10": 0.55, "@15": 0.5},
            "mrr": {"@all": 1.0},
        },
        metadata={
            "run_timestamp": "2026-03-19T12:00:00+00:00",
            "dataset_version": "1.0",
            "k_values": [5, 10, 15],
            "num_queries": 2,
        },
    )


def _make_config_snapshot() -> dict:
    """Create a mock config snapshot."""
    return {
        "embedding_base_url": "http://localhost:8001/v1",
        "embedding_model": "Qwen/Qwen3-Embedding-8B",
        "chroma_persist_dir": "./data/chroma",
        "retrieval_n_results": 15,
        "retrieval_similarity_threshold": 0.45,
        "reranker_enabled": False,
        "reranker_model": "N/A",
        "chunk_max_tokens": 512,
    }


# ---------------------------------------------------------------------------
# Tests
# ---------------------------------------------------------------------------


class TestGenerateMarkdownReport:
    """Tests for generate_markdown_report."""

    def test_contains_title(self) -> None:
        result = _make_mock_result()
        config = _make_config_snapshot()
        md = generate_markdown_report(result, config)
        assert "# Baseline Retrieval Metrics" in md

    def test_contains_config_table(self) -> None:
        result = _make_mock_result()
        config = _make_config_snapshot()
        md = generate_markdown_report(result, config)
        assert "## Pipeline Configuration" in md
        assert "`embedding_model`" in md
        assert "`Qwen/Qwen3-Embedding-8B`" in md
        assert "`retrieval_n_results`" in md

    def test_contains_aggregate_results(self) -> None:
        result = _make_mock_result()
        config = _make_config_snapshot()
        md = generate_markdown_report(result, config)
        assert "## Aggregate Results" in md
        assert "precision" in md
        assert "recall" in md

    def test_contains_note_section(self) -> None:
        result = _make_mock_result()
        config = _make_config_snapshot()
        md = generate_markdown_report(result, config)
        assert "## Note" in md
        assert "similarity threshold" in md

    def test_contains_footer_metadata(self) -> None:
        result = _make_mock_result()
        config = _make_config_snapshot()
        md = generate_markdown_report(result, config)
        assert "2026-03-19" in md
        assert "v1.0" in md
        assert "2" in md  # num_queries


class TestGenerateJsonReport:
    """Tests for generate_json_report."""

    def test_has_required_keys(self) -> None:
        result = _make_mock_result()
        config = _make_config_snapshot()
        report = generate_json_report(result, config)
        assert "metadata" in report
        assert "aggregate" in report
        assert "per_query" in report

    def test_metadata_structure(self) -> None:
        result = _make_mock_result()
        config = _make_config_snapshot()
        report = generate_json_report(result, config)
        meta = report["metadata"]
        assert meta["run_timestamp"] == "2026-03-19T12:00:00+00:00"
        assert meta["pipeline_config"] == config
        assert meta["dataset_version"] == "1.0"
        assert meta["num_queries"] == 2
        assert meta["k_values"] == [5, 10, 15]

    def test_per_query_count(self) -> None:
        result = _make_mock_result()
        config = _make_config_snapshot()
        report = generate_json_report(result, config)
        assert len(report["per_query"]) == 2

    def test_per_query_fields(self) -> None:
        result = _make_mock_result()
        config = _make_config_snapshot()
        report = generate_json_report(result, config)
        q = report["per_query"][0]
        assert q["query_id"] == "q001"
        assert q["query"] == "What is SCORM?"
        assert "retrieved_ids" in q
        assert "relevant_ids" in q
        assert "metrics" in q

    def test_aggregate_values_match(self) -> None:
        result = _make_mock_result()
        config = _make_config_snapshot()
        report = generate_json_report(result, config)
        assert report["aggregate"]["precision"]["@5"] == pytest.approx(0.4)
        assert report["aggregate"]["recall"]["@5"] == pytest.approx(0.8333)

    def test_json_serializable(self) -> None:
        result = _make_mock_result()
        config = _make_config_snapshot()
        report = generate_json_report(result, config)
        # Should not raise
        json.dumps(report, ensure_ascii=False)


class TestConfigSnapshot:
    """Tests for build_config_snapshot."""

    def test_has_required_keys(self) -> None:
        from scorm_agents.config import Settings

        settings = Settings(
            embedding_base_url="http://test:8001/v1",
            embedding_model="test-model",
            chroma_persist_dir="./test/chroma",
            retrieval_n_results=15,
            retrieval_similarity_threshold=0.45,
            reranker_enabled=False,
            reranker_model="test-reranker",
            chunk_max_tokens=512,
        )
        snap = build_config_snapshot(settings)
        required_keys = {
            "embedding_base_url",
            "embedding_model",
            "chroma_persist_dir",
            "retrieval_n_results",
            "retrieval_similarity_threshold",
            "reranker_enabled",
            "reranker_model",
            "chunk_max_tokens",
        }
        assert required_keys.issubset(snap.keys())

    def test_reranker_disabled_shows_na(self) -> None:
        from scorm_agents.config import Settings

        settings = Settings(reranker_enabled=False, reranker_model="some-model")
        snap = build_config_snapshot(settings)
        assert snap["reranker_model"] == "N/A"

    def test_reranker_enabled_shows_model(self) -> None:
        from scorm_agents.config import Settings

        settings = Settings(reranker_enabled=True, reranker_model="my-reranker")
        snap = build_config_snapshot(settings)
        assert snap["reranker_model"] == "my-reranker"
