"""Phase 5.2 tests — Retrieval Quality Fixes.

Tests:
  - TestInstructPrefix: query prefix format + embed_queries prepends (2 tests)
  - TestDoclingRetry: convert_and_chunk retries on ConnectError (1 test)
  - TestWriterPipeline: deterministic 3-step pipeline with 2 LLM calls (1 test)

Total: 4 tests
"""

import unittest
from pathlib import Path
from unittest.mock import AsyncMock, MagicMock, patch

import pytest

from scorm_agents.config import Settings


# ────────────────────────────────────────────────────────────────────
# 1. TestInstructPrefix
# ────────────────────────────────────────────────────────────────────

class TestInstructPrefix(unittest.TestCase):
    """QUERY_INSTRUCT_PREFIX and embed_queries behave correctly (5.2a)."""

    def test_query_instruct_prefix_format(self):
        """QUERY_INSTRUCT_PREFIX has correct Instruct:...Query: format."""
        from scorm_agents.clients.embeddings import QUERY_INSTRUCT_PREFIX
        assert "Instruct:" in QUERY_INSTRUCT_PREFIX
        assert "Query:" in QUERY_INSTRUCT_PREFIX

    @pytest.mark.asyncio
    async def test_embed_queries_prepends_prefix(self):
        """embed_queries() prepends prefix to each query."""
        from scorm_agents.clients.embeddings import embed_queries, QUERY_INSTRUCT_PREFIX

        mock_emb = AsyncMock()
        mock_emb.aembed_documents = AsyncMock(return_value=[[0.1] * 10, [0.2] * 10])

        await embed_queries(mock_emb, ["test query 1", "test query 2"])

        call_args = mock_emb.aembed_documents.call_args[0][0]
        assert len(call_args) == 2
        for formatted in call_args:
            assert formatted.startswith("Instruct:")
            assert "Query:" in formatted


# ────────────────────────────────────────────────────────────────────
# 2. TestDoclingRetry
# ────────────────────────────────────────────────────────────────────

class TestDoclingRetry(unittest.TestCase):
    """convert_and_chunk retries on connection errors (5.2c)."""

    @pytest.mark.asyncio
    async def test_convert_and_chunk_retries_on_connect_error(self):
        """convert_and_chunk retries on ConnectError."""
        from scorm_agents.ingestion.docling_client import (
            ConversionResult,
            DoclingServeClient,
        )
        import httpx

        client = DoclingServeClient(
            "http://fake:5001", max_retries=3, retry_delay=0.01
        )

        # Mock _submit_task to fail twice then succeed
        call_count = 0

        async def mock_submit(*args, **kwargs):
            nonlocal call_count
            call_count += 1
            if call_count < 3:
                raise httpx.ConnectError("Connection refused")
            return "task-123"

        client._submit_task = mock_submit
        client._poll_until_done = AsyncMock()
        client._fetch_result = AsyncMock(
            return_value=ConversionResult(chunks=[], docling_document=None)
        )

        result = await client.convert_and_chunk(Path("/tmp/test.pdf"))
        assert call_count == 3  # 2 failures + 1 success


# ────────────────────────────────────────────────────────────────────
# 3. TestWriterPipeline
# ────────────────────────────────────────────────────────────────────

class TestWriterPipeline(unittest.TestCase):
    """write_lesson is a deterministic 3-step pipeline (5.2e)."""

    @pytest.mark.asyncio
    @patch("scorm_agents.writer.agent._retrieve_and_rerank")
    @patch("scorm_agents.writer.agent._generate_queries")
    @patch("scorm_agents.writer.agent.create_llm")
    async def test_write_lesson_deterministic_pipeline(
        self, mock_llm_fn, mock_gen_queries, mock_retrieve
    ):
        """write_lesson makes exactly 2 LLM calls (queries + generation)."""
        from scorm_agents.writer.agent import write_lesson

        mock_gen_queries.return_value = ["query 1", "query 2"]
        mock_retrieve.return_value = ["[Source 1] Chunk text"]

        mock_llm = AsyncMock()
        mock_llm.ainvoke.return_value = MagicMock(content="# Lesson\n\nContent here")
        mock_llm_fn.return_value = mock_llm

        result = await write_lesson(
            settings=Settings(),
            lesson_title="Test",
            objectives=["Obj 1"],
            module_title="Mod 1",
            course_title="Course 1",
        )

        assert result.title == "Test"
        assert "Content here" in result.content
        # Verify: _generate_queries called once, LLM called once for generation
        mock_gen_queries.assert_called_once()
        mock_llm.ainvoke.assert_called_once()
