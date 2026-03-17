"""Phase 1 tests — Critical RAG Fixes.

Tests:
  - TestRemoteHeadingPrepend: heading prepend in remote path (3 tests)
  - TestChunkSizeDefault: chunk_max_tokens defaults (2 tests)
  - TestMultilingualQueries: same-language query generation prompt (2 tests)
"""

import inspect
import json
import pytest
from unittest.mock import AsyncMock, MagicMock, patch

from scorm_agents.config import Settings


# ────────────────────────────────────────────────────────────────────
# 1. TestRemoteHeadingPrepend
# ────────────────────────────────────────────────────────────────────

class TestRemoteHeadingPrepend:
    """Remote path (_fetch_result) prepends heading hierarchy to chunk text."""

    @pytest.mark.asyncio
    async def test_fetch_result_prepends_headings(self):
        """Chunks with headings get 'Chapter 1 > Section 1.1\n\nraw chunk' format."""
        from scorm_agents.ingestion.docling_client import DoclingServeClient

        mock_response = MagicMock()
        mock_response.raise_for_status = MagicMock()
        mock_response.json.return_value = {
            "document": {"some": "doc"},
            "chunks": [
                {
                    "text": "raw chunk",
                    "headings": ["Chapter 1", "Section 1.1"],
                    "chunk_index": 0,
                    "filename": "test.pdf",
                },
            ],
        }

        mock_http_client = AsyncMock()
        mock_http_client.get.return_value = mock_response

        client = DoclingServeClient("http://test:5001")
        client._client = mock_http_client

        from pathlib import Path
        result = await client._fetch_result("task-123", Path("test.pdf"))

        assert len(result.chunks) == 1
        assert result.chunks[0].text == "Chapter 1 > Section 1.1\n\nraw chunk"

    @pytest.mark.asyncio
    async def test_fetch_result_no_headings(self):
        """Chunks with empty headings get raw text only (no prefix)."""
        from scorm_agents.ingestion.docling_client import DoclingServeClient

        mock_response = MagicMock()
        mock_response.raise_for_status = MagicMock()
        mock_response.json.return_value = {
            "chunks": [
                {
                    "text": "raw text only",
                    "headings": [],
                    "chunk_index": 0,
                    "filename": "test.pdf",
                },
            ],
        }

        mock_http_client = AsyncMock()
        mock_http_client.get.return_value = mock_response

        client = DoclingServeClient("http://test:5001")
        client._client = mock_http_client

        from pathlib import Path
        result = await client._fetch_result("task-456", Path("test.pdf"))

        assert result.chunks[0].text == "raw text only"

    @pytest.mark.asyncio
    async def test_fetch_result_preserves_headings_metadata(self):
        """DocumentChunk.headings still contains the raw headings list."""
        from scorm_agents.ingestion.docling_client import DoclingServeClient

        mock_response = MagicMock()
        mock_response.raise_for_status = MagicMock()
        mock_response.json.return_value = {
            "chunks": [
                {
                    "text": "chunk text",
                    "headings": ["Chapter 1", "Section 1.1"],
                    "chunk_index": 0,
                    "filename": "test.pdf",
                },
            ],
        }

        mock_http_client = AsyncMock()
        mock_http_client.get.return_value = mock_response

        client = DoclingServeClient("http://test:5001")
        client._client = mock_http_client

        from pathlib import Path
        result = await client._fetch_result("task-789", Path("test.pdf"))

        # headings metadata preserved independently of text prepend
        assert result.chunks[0].headings == ["Chapter 1", "Section 1.1"]


# ────────────────────────────────────────────────────────────────────
# 2. TestChunkSizeDefault
# ────────────────────────────────────────────────────────────────────

class TestChunkSizeDefault:
    """chunk_max_tokens defaults to 512 in both config and chunker."""

    def test_config_default_chunk_max_tokens(self):
        """get_settings().chunk_max_tokens == 512."""
        from scorm_agents.config import get_settings
        s = get_settings()
        assert s.chunk_max_tokens == 512

    def test_chunker_default_matches_config(self):
        """chunk_document function default max_tokens parameter is 512."""
        from scorm_agents.ingestion.chunker import chunk_document
        sig = inspect.signature(chunk_document)
        default = sig.parameters["max_tokens"].default
        assert default == 512, f"Expected 512, got {default}"


# ────────────────────────────────────────────────────────────────────
# 3. TestMultilingualQueries
# ────────────────────────────────────────────────────────────────────

class TestMultilingualQueries:
    """Query generation prompt includes same-language instruction."""

    @pytest.mark.asyncio
    async def test_query_prompt_contains_language_instruction(self):
        """Prompt sent to LLM contains 'SAME LANGUAGE' instruction."""
        settings = Settings()

        mock_llm = AsyncMock()
        mock_response = MagicMock()
        mock_response.content = json.dumps(["query 1", "query 2", "query 3"])
        mock_llm.ainvoke.return_value = mock_response

        with patch("scorm_agents.writer.agent.create_llm", return_value=mock_llm):
            from scorm_agents.writer.agent import _generate_queries
            await _generate_queries(
                settings,
                lesson_title="Тест урока",
                objectives=["Цель 1"],
                module_title="Модуль",
                course_title="Курс",
            )

        # Capture the prompt sent to LLM
        prompt = mock_llm.ainvoke.call_args[0][0]
        assert "SAME LANGUAGE" in prompt

    @pytest.mark.asyncio
    async def test_query_prompt_contains_critical_keyword(self):
        """Prompt contains 'CRITICAL' keyword for emphasis."""
        settings = Settings()

        mock_llm = AsyncMock()
        mock_response = MagicMock()
        mock_response.content = json.dumps(["q1"])
        mock_llm.ainvoke.return_value = mock_response

        with patch("scorm_agents.writer.agent.create_llm", return_value=mock_llm):
            from scorm_agents.writer.agent import _generate_queries
            await _generate_queries(
                settings,
                lesson_title="Test",
                objectives=[],
                module_title="M",
                course_title="C",
            )

        prompt = mock_llm.ainvoke.call_args[0][0]
        assert "CRITICAL" in prompt
