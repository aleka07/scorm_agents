"""Phase 2 tests — Retrieval Quality Tuning.

Tests:
  - TestConfigDefaults: new/changed config defaults (5 tests)
  - TestSimilarityThreshold: cosine path distance filter (2 tests)
  - TestNResultsConfig: n_results passed to store.query (1 test)
  - TestWriterCitationPrompt: system prompt cites [Source N] (1 test)
  - TestFullSourceChunks: source_chunks stored untruncated (1 test)
"""

import json
import pytest
from unittest.mock import AsyncMock, MagicMock, patch

from scorm_agents.config import Settings, get_settings


# ────────────────────────────────────────────────────────────────────
# 1. TestConfigDefaults
# ────────────────────────────────────────────────────────────────────

class TestConfigDefaults:
    """Verify Phase 2 default values in Settings."""

    def test_temperature_default(self):
        s = Settings()
        assert s.llm_temperature == 0.3

    def test_reranker_top_n_default(self):
        s = Settings()
        assert s.reranker_top_n == 10

    def test_retrieval_top_n_default(self):
        s = Settings()
        assert s.retrieval_top_n == 10

    def test_similarity_threshold_default(self):
        s = Settings()
        assert s.retrieval_similarity_threshold == 0.45

    def test_retrieval_n_results_default(self):
        s = Settings()
        assert s.retrieval_n_results == 15


# ────────────────────────────────────────────────────────────────────
# 2. TestSimilarityThreshold
# ────────────────────────────────────────────────────────────────────

class TestSimilarityThreshold:
    """Cosine path filters chunks by distance threshold."""

    @pytest.mark.asyncio
    async def test_cosine_path_filters_by_threshold(self):
        """Chunks with distance >= threshold are filtered out."""
        settings = Settings(reranker_enabled=False, retrieval_similarity_threshold=0.45)

        mock_embeddings = AsyncMock()
        mock_embeddings.aembed_documents.return_value = [[0.1, 0.2, 0.3]]

        mock_store = MagicMock()
        mock_store.query.return_value = {
            "documents": [["chunk_close", "chunk_ok", "chunk_far", "chunk_very_far"]],
            "distances": [[0.2, 0.3, 0.5, 0.6]],
            "metadatas": [[{"headings": "[]"}, {"headings": "[]"}, {"headings": "[]"}, {"headings": "[]"}]],
        }

        with patch("scorm_agents.writer.agent.create_embeddings", return_value=mock_embeddings), \
             patch("scorm_agents.writer.agent.VectorStore", return_value=mock_store):
            from scorm_agents.writer.agent import _retrieve_and_rerank
            result = await _retrieve_and_rerank(settings, ["test query"], "Test Lesson", None)

        # Only chunks with distance < 0.45 survive (0.2, 0.3)
        assert len(result) <= 2

    @pytest.mark.asyncio
    async def test_cosine_path_no_chunks_above_threshold(self):
        """All chunks below threshold → all survive."""
        settings = Settings(reranker_enabled=False, retrieval_similarity_threshold=0.9)

        mock_embeddings = AsyncMock()
        mock_embeddings.aembed_documents.return_value = [[0.1, 0.2, 0.3]]

        mock_store = MagicMock()
        mock_store.query.return_value = {
            "documents": [["chunk_a", "chunk_b", "chunk_c"]],
            "distances": [[0.1, 0.2, 0.3]],
            "metadatas": [[{"headings": "[]"}, {"headings": "[]"}, {"headings": "[]"}]],
        }

        with patch("scorm_agents.writer.agent.create_embeddings", return_value=mock_embeddings), \
             patch("scorm_agents.writer.agent.VectorStore", return_value=mock_store):
            from scorm_agents.writer.agent import _retrieve_and_rerank
            result = await _retrieve_and_rerank(settings, ["test query"], "Test Lesson", None)

        # All below threshold, all survive
        assert len(result) == 3


# ────────────────────────────────────────────────────────────────────
# 3. TestNResultsConfig
# ────────────────────────────────────────────────────────────────────

class TestNResultsConfig:
    """n_results is passed from config, not hardcoded."""

    @pytest.mark.asyncio
    async def test_n_results_passed_to_store_query(self):
        """store.query called with n_results=15 (from config), not 50."""
        settings = Settings(reranker_enabled=False, retrieval_n_results=15)

        mock_embeddings = AsyncMock()
        mock_embeddings.aembed_documents.return_value = [[0.1, 0.2, 0.3]]

        mock_store = MagicMock()
        mock_store.query.return_value = {
            "documents": [["chunk"]],
            "distances": [[0.1]],
            "metadatas": [[{"headings": "[]"}]],
        }

        with patch("scorm_agents.writer.agent.create_embeddings", return_value=mock_embeddings), \
             patch("scorm_agents.writer.agent.VectorStore", return_value=mock_store):
            from scorm_agents.writer.agent import _retrieve_and_rerank
            await _retrieve_and_rerank(settings, ["test query"], "Test Lesson", None)

        # Verify store.query was called with n_results=15
        call_kwargs = mock_store.query.call_args
        assert call_kwargs[1]["n_results"] == 15 or call_kwargs.kwargs["n_results"] == 15


# ────────────────────────────────────────────────────────────────────
# 4. TestWriterCitationPrompt
# ────────────────────────────────────────────────────────────────────

class TestWriterCitationPrompt:
    """Writer system prompt includes citation instruction."""

    def test_system_prompt_contains_citation_instruction(self):
        """WRITER_SYSTEM_PROMPT contains 'Source N' or 'cite' keyword."""
        from scorm_agents.writer.agent import WRITER_SYSTEM_PROMPT
        assert "Source N" in WRITER_SYSTEM_PROMPT or "cite" in WRITER_SYSTEM_PROMPT.lower()


# ────────────────────────────────────────────────────────────────────
# 5. TestFullSourceChunks
# ────────────────────────────────────────────────────────────────────

class TestFullSourceChunks:
    """In the ReAct agent, source_chunks are managed internally (ADR-052)."""

    @pytest.mark.asyncio
    async def test_write_lesson_returns_empty_source_chunks(self):
        """ReAct write_lesson returns empty source_chunks (agent manages retrieval)."""
        settings = Settings(reranker_enabled=False)

        mock_agent = AsyncMock()
        final_msg = MagicMock()
        final_msg.content = "# Lesson\n\nContent."
        final_msg.type = "ai"
        final_msg.tool_calls = []
        mock_agent.ainvoke.return_value = {"messages": [final_msg]}

        with patch("scorm_agents.writer.agent.create_writer_tools", return_value=[]), \
             patch("scorm_agents.writer.agent.create_llm"), \
             patch("scorm_agents.writer.agent.create_react_agent", return_value=mock_agent):
            from scorm_agents.writer.agent import write_lesson
            result = await write_lesson(settings, "Test", ["Obj"], "Mod", "Course")

        # ReAct agent: source_chunks is always empty (agent manages retrieval internally)
        assert result.source_chunks == []
