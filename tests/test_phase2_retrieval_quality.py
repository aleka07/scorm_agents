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

    @pytest.mark.asyncio
    async def test_system_prompt_contains_citation_instruction(self):
        """system_prompt contains '[Source N]' or 'cite' keyword."""
        settings = Settings(reranker_enabled=False)

        mock_embeddings = AsyncMock()
        mock_embeddings.aembed_documents.return_value = [[0.1, 0.2]]

        mock_store = MagicMock()
        mock_store.query.return_value = {
            "documents": [["Test chunk content for the lesson"]],
            "distances": [[0.1]],
            "metadatas": [[{"headings": "[]"}]],
        }

        mock_llm = AsyncMock()
        mock_response = MagicMock()
        mock_response.content = "# Test Lesson\n\nSome content."
        mock_llm.ainvoke.return_value = mock_response

        with patch("scorm_agents.writer.agent.create_embeddings", return_value=mock_embeddings), \
             patch("scorm_agents.writer.agent.VectorStore", return_value=mock_store), \
             patch("scorm_agents.writer.agent.create_llm", return_value=mock_llm), \
             patch("scorm_agents.writer.agent._generate_queries", return_value=["test query"]):
            from scorm_agents.writer.agent import write_lesson
            await write_lesson(settings, "Test Lesson", ["Obj 1"], "Module 1", "Course 1")

        # Capture the system prompt from llm.ainvoke call
        call_args = mock_llm.ainvoke.call_args[0][0]
        system_prompt = call_args[0]["content"]
        assert "Source N" in system_prompt or "cite" in system_prompt.lower()


# ────────────────────────────────────────────────────────────────────
# 5. TestFullSourceChunks
# ────────────────────────────────────────────────────────────────────

class TestFullSourceChunks:
    """source_chunks stored without 500-char truncation."""

    @pytest.mark.asyncio
    async def test_source_chunks_not_truncated(self):
        """LessonContent.source_chunks contain full text (>500 chars)."""
        settings = Settings(reranker_enabled=False)

        long_chunk = "A" * 800  # 800 chars, would be truncated to 500 if bug exists

        mock_embeddings = AsyncMock()
        mock_embeddings.aembed_documents.return_value = [[0.1, 0.2]]

        mock_store = MagicMock()
        mock_store.query.return_value = {
            "documents": [[long_chunk]],
            "distances": [[0.1]],
            "metadatas": [[{"headings": "[]"}]],
        }

        mock_llm = AsyncMock()
        mock_response = MagicMock()
        mock_response.content = "# Lesson\n\nContent."
        mock_llm.ainvoke.return_value = mock_response

        with patch("scorm_agents.writer.agent.create_embeddings", return_value=mock_embeddings), \
             patch("scorm_agents.writer.agent.VectorStore", return_value=mock_store), \
             patch("scorm_agents.writer.agent.create_llm", return_value=mock_llm), \
             patch("scorm_agents.writer.agent._generate_queries", return_value=["test query"]):
            from scorm_agents.writer.agent import write_lesson
            result = await write_lesson(settings, "Test", ["Obj"], "Mod", "Course")

        assert len(result.source_chunks) == 1
        assert len(result.source_chunks[0]) == 800  # Full length, not truncated to 500
