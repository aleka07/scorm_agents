"""Phase 12.5 tests — Reranker Bypass: Config + Cosine-Ranked Retrieval + Health Check.

Tests:
  - TestRerankerBypassConfig: defaults & env override (3 tests)
  - TestCosineRankedRetrieval: cosine path top-N, dedup, empty (3 tests)
  - TestRerankerEnabledPath: reranker branch unchanged (1 test)
  - TestHealthCheckConditional: disabled/enabled output (2 tests)
"""

import os
import pytest
from unittest.mock import AsyncMock, MagicMock, patch

from scorm_agents.config import Settings


# ────────────────────────────────────────────────────────────────────
# 1. TestRerankerBypassConfig
# ────────────────────────────────────────────────────────────────────

class TestRerankerBypassConfig:
    """Config defaults and env override for reranker bypass."""

    def test_reranker_enabled_defaults_false(self):
        s = Settings()
        assert s.reranker_enabled is False

    def test_retrieval_top_n_defaults_15(self):
        s = Settings()
        assert s.retrieval_top_n == 15

    def test_reranker_enabled_env_override(self, monkeypatch):
        monkeypatch.setenv("SCORM_RERANKER_ENABLED", "true")
        s = Settings()
        assert s.reranker_enabled is True


# ────────────────────────────────────────────────────────────────────
# 2. TestCosineRankedRetrieval
# ────────────────────────────────────────────────────────────────────

class TestCosineRankedRetrieval:
    """Cosine-ranked retrieval path (reranker disabled)."""

    @pytest.mark.asyncio
    async def test_cosine_path_returns_top_n_by_distance(self):
        """Mock VectorStore.query → documents+distances. Returns top-N sorted by distance."""
        settings = Settings(reranker_enabled=False, retrieval_top_n=3)

        # 5 chunks with distances — top 3 by smallest distance should be returned
        mock_query_result = {
            "documents": [["chunk_A", "chunk_B", "chunk_C", "chunk_D", "chunk_E"]],
            "distances": [[0.3, 0.1, 0.5, 0.2, 0.4]],
            "metadatas": [[{"headings": "[]"}, {"headings": "[]"}, {"headings": "[]"}, {"headings": "[]"}, {"headings": "[]"}]],
        }

        mock_store = MagicMock()
        mock_store.query.return_value = mock_query_result

        mock_embed = AsyncMock()
        mock_embed.aembed_documents.return_value = [[0.1, 0.2, 0.3]]  # 1 query embedding

        with patch("scorm_agents.writer.agent.VectorStore", return_value=mock_store), \
             patch("scorm_agents.writer.agent.create_embeddings", return_value=mock_embed):
            from scorm_agents.writer.agent import _retrieve_and_rerank
            result = await _retrieve_and_rerank(
                settings, queries=["test query"], lesson_title="Test Lesson",
                doc_ids=None,
            )

        # Should be sorted by distance ascending: B(0.1), D(0.2), A(0.3)
        assert result == ["chunk_B", "chunk_D", "chunk_A"]

    @pytest.mark.asyncio
    async def test_cosine_path_deduplicates_keeps_best_distance(self):
        """Two queries return overlapping chunks — keeps best (smallest) distance."""
        settings = Settings(reranker_enabled=False, retrieval_top_n=5)

        # Query 1: chunk_A at distance 0.5, chunk_B at 0.2
        result1 = {
            "documents": [["chunk_A", "chunk_B"]],
            "distances": [[0.5, 0.2]],
            "metadatas": [[{"headings": "[]"}, {"headings": "[]"}]],
        }
        # Query 2: chunk_A at distance 0.3 (better), chunk_C at 0.1
        result2 = {
            "documents": [["chunk_A", "chunk_C"]],
            "distances": [[0.3, 0.1]],
            "metadatas": [[{"headings": "[]"}, {"headings": "[]"}]],
        }

        mock_store = MagicMock()
        mock_store.query.side_effect = [result1, result2]

        mock_embed = AsyncMock()
        # 2 queries → 2 embeddings
        mock_embed.aembed_documents.return_value = [[0.1, 0.2], [0.3, 0.4]]

        with patch("scorm_agents.writer.agent.VectorStore", return_value=mock_store), \
             patch("scorm_agents.writer.agent.create_embeddings", return_value=mock_embed):
            from scorm_agents.writer.agent import _retrieve_and_rerank
            result = await _retrieve_and_rerank(
                settings, queries=["q1", "q2"], lesson_title="Test",
                doc_ids=None,
            )

        # chunk_C(0.1), chunk_B(0.2), chunk_A(0.3 — best of 0.5 and 0.3)
        assert result == ["chunk_C", "chunk_B", "chunk_A"]

    @pytest.mark.asyncio
    async def test_cosine_path_empty_results(self):
        """Empty query results → returns []."""
        settings = Settings(reranker_enabled=False, retrieval_top_n=15)

        mock_store = MagicMock()
        mock_store.query.return_value = {"documents": [[]], "distances": [[]]}

        mock_embed = AsyncMock()
        mock_embed.aembed_documents.return_value = [[0.1]]

        with patch("scorm_agents.writer.agent.VectorStore", return_value=mock_store), \
             patch("scorm_agents.writer.agent.create_embeddings", return_value=mock_embed):
            from scorm_agents.writer.agent import _retrieve_and_rerank
            result = await _retrieve_and_rerank(
                settings, queries=["q"], lesson_title="Test", doc_ids=None,
            )

        assert result == []


# ────────────────────────────────────────────────────────────────────
# 3. TestRerankerEnabledPath
# ────────────────────────────────────────────────────────────────────

class TestRerankerEnabledPath:
    """Reranker-enabled path — original behavior unchanged."""

    @pytest.mark.asyncio
    async def test_reranker_path_calls_reranker_client(self):
        """When reranker_enabled=True, RerankerClient.rerank() is called."""
        settings = Settings(reranker_enabled=True, reranker_top_n=2)

        mock_query_result = {
            "documents": [["chunk_X", "chunk_Y", "chunk_Z"]],
            "distances": [[0.1, 0.2, 0.3]],
            "metadatas": [[{"headings": "[]"}, {"headings": "[]"}, {"headings": "[]"}]],
        }

        mock_store = MagicMock()
        mock_store.query.return_value = mock_query_result

        mock_embed = AsyncMock()
        mock_embed.aembed_documents.return_value = [[0.1, 0.2]]

        # Mock RerankerClient as an async context manager
        mock_reranker_instance = AsyncMock()
        # rerank returns objects with .index attribute
        rerank_result_0 = MagicMock()
        rerank_result_0.index = 2  # chunk_Z
        rerank_result_1 = MagicMock()
        rerank_result_1.index = 0  # chunk_X
        mock_reranker_instance.rerank.return_value = [rerank_result_0, rerank_result_1]

        mock_reranker_cls = MagicMock()
        mock_reranker_cls.return_value.__aenter__ = AsyncMock(return_value=mock_reranker_instance)
        mock_reranker_cls.return_value.__aexit__ = AsyncMock(return_value=False)

        with patch("scorm_agents.writer.agent.VectorStore", return_value=mock_store), \
             patch("scorm_agents.writer.agent.create_embeddings", return_value=mock_embed), \
             patch("scorm_agents.writer.agent.RerankerClient", mock_reranker_cls):
            from scorm_agents.writer.agent import _retrieve_and_rerank
            result = await _retrieve_and_rerank(
                settings, queries=["q"], lesson_title="Test Lesson", doc_ids=None,
            )

        # RerankerClient.rerank was called
        mock_reranker_instance.rerank.assert_called_once()
        call_kwargs = mock_reranker_instance.rerank.call_args
        assert call_kwargs.kwargs.get("top_n") == 2 or call_kwargs[1].get("top_n") == 2

        # Results in reranked order: chunk_Z, chunk_X
        assert result == ["chunk_Z", "chunk_X"]


# ────────────────────────────────────────────────────────────────────
# 4. TestHealthCheckConditional
# ────────────────────────────────────────────────────────────────────

class TestHealthCheckConditional:
    """Conditional reranker health check (ADR-038)."""

    @pytest.mark.asyncio
    async def test_health_check_disabled_shows_skip(self, capsys):
        """reranker_enabled=False → '⏭ Reranker: Disabled' in output."""
        mock_settings = Settings(reranker_enabled=False)

        # Mock httpx.AsyncClient for LLM + Embedding
        mock_response = MagicMock()
        mock_response.status_code = 200
        mock_response.raise_for_status = MagicMock()
        mock_response.json.return_value = {"data": [{"id": "test-model"}]}

        mock_client = AsyncMock()
        mock_client.get.return_value = mock_response
        mock_client.__aenter__ = AsyncMock(return_value=mock_client)
        mock_client.__aexit__ = AsyncMock(return_value=False)

        # get_settings and httpx are imported locally inside _health_check,
        # so we patch at the source modules
        with patch("scorm_agents.config.get_settings", return_value=mock_settings), \
             patch("httpx.AsyncClient", return_value=mock_client):
            from scorm_agents.cli import _health_check
            await _health_check()

        captured = capsys.readouterr()
        assert "⏭ Reranker: Disabled" in captured.out

    @pytest.mark.asyncio
    async def test_health_check_enabled_pings_reranker(self, capsys):
        """reranker_enabled=True → '✅ Reranker:' in output."""
        mock_settings = Settings(reranker_enabled=True)

        mock_response = MagicMock()
        mock_response.status_code = 200
        mock_response.raise_for_status = MagicMock()
        mock_response.json.return_value = {"data": [{"id": "test-reranker"}]}

        mock_client = AsyncMock()
        mock_client.get.return_value = mock_response
        mock_client.__aenter__ = AsyncMock(return_value=mock_client)
        mock_client.__aexit__ = AsyncMock(return_value=False)

        with patch("scorm_agents.config.get_settings", return_value=mock_settings), \
             patch("httpx.AsyncClient", return_value=mock_client):
            from scorm_agents.cli import _health_check
            await _health_check()

        captured = capsys.readouterr()
        assert "✅ Reranker:" in captured.out
