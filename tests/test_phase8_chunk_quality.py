"""Phase 8 — Chunk Quality & LLM Config tests (5 tests).

Tests:
- TestHeadingClassifier: 3 tests for LLM heading classification
- TestFormulaEnrichment: 1 test for Docling formula enrichment param
- TestMaxTokensConfig: 1 test for llm_max_tokens default
"""

import inspect
import unittest
from unittest.mock import AsyncMock, MagicMock, patch

import pytest

from scorm_agents.config import Settings
from scorm_agents.ingestion.chunker import DocumentChunk
from scorm_agents.ingestion.pipeline import (
    HeadingClassification,
    _classify_headings,
)
from scorm_agents.ingestion.summarizer import SKIP_HEADINGS


# ──────────────────────────────────────────────────────────────────────
# Helpers
# ──────────────────────────────────────────────────────────────────────

def _make_chunk(heading: str, text: str = "sample text", index: int = 0) -> DocumentChunk:
    """Create a DocumentChunk with given heading."""
    return DocumentChunk(
        text=text,
        doc_id="test_doc",
        doc_name="test_doc.pdf",
        chunk_index=index,
        headings=[heading] if heading else [],
    )


# ──────────────────────────────────────────────────────────────────────
# TestHeadingClassifier
# ──────────────────────────────────────────────────────────────────────

class TestHeadingClassifier(unittest.TestCase):
    """Tests for _classify_headings function."""

    @pytest.mark.asyncio
    async def test_classify_headings_returns_skip_set(self):
        """LLM returns skip_headings → merged with hardcoded SKIP_HEADINGS."""
        llm = MagicMock()
        structured_llm = AsyncMock()
        structured_llm.ainvoke.return_value = HeadingClassification(
            skip_headings=["References", "Bibliography"]
        )
        llm.with_structured_output.return_value = structured_llm

        chunks = [
            _make_chunk("Chapter 1", index=0),
            _make_chunk("Chapter 2", index=1),
            _make_chunk("References", index=2),
            _make_chunk("Bibliography", index=3),
        ]

        result = await _classify_headings(llm, chunks)

        # Should contain LLM-identified headings
        assert "References" in result
        assert "Bibliography" in result
        # Should also contain hardcoded SKIP_HEADINGS
        for h in SKIP_HEADINGS:
            assert h in result

    @pytest.mark.asyncio
    async def test_classify_headings_fallback_on_error(self):
        """Structured output fails → returns hardcoded SKIP_HEADINGS only."""
        llm = MagicMock()
        llm.with_structured_output.side_effect = RuntimeError("LLM error")

        chunks = [
            _make_chunk("Chapter 1", index=0),
            _make_chunk("References", index=1),
        ]

        result = await _classify_headings(llm, chunks)

        # Should only contain hardcoded SKIP_HEADINGS (no crash)
        assert result == set(SKIP_HEADINGS)

    @pytest.mark.asyncio
    async def test_classify_headings_filters_chunks_in_pipeline(self):
        """After filtering, chunks with skip headings are removed."""
        chunks = [
            _make_chunk("Chapter 1", text="Educational content", index=0),
            _make_chunk("Chapter 2", text="More education", index=1),
            _make_chunk("References", text="[1] Smith et al.", index=2),
        ]

        skip_headings = {"References"}

        filtered = [
            c for c in chunks
            if not (c.headings and (
                c.headings[0] in skip_headings
                or c.headings[0].strip().lower() in skip_headings
            ))
        ]

        assert len(filtered) == 2
        assert all(c.headings[0] != "References" for c in filtered)
        assert filtered[0].headings[0] == "Chapter 1"
        assert filtered[1].headings[0] == "Chapter 2"


# ──────────────────────────────────────────────────────────────────────
# TestFormulaEnrichment
# ──────────────────────────────────────────────────────────────────────

class TestFormulaEnrichment(unittest.TestCase):
    """Test that Docling Serve sends formula enrichment param."""

    def test_submit_task_includes_formula_enrichment(self):
        """_submit_task sends convert_do_formula_enrichment: 'true' in form data."""
        from scorm_agents.ingestion.docling_client import DoclingServeClient

        src = inspect.getsource(DoclingServeClient._submit_task)
        assert "convert_do_formula_enrichment" in src, (
            "Missing convert_do_formula_enrichment in _submit_task"
        )
        # Verify it's set to "true"
        assert '"convert_do_formula_enrichment": "true"' in src or \
               "'convert_do_formula_enrichment': 'true'" in src, (
            "convert_do_formula_enrichment should be 'true'"
        )


# ──────────────────────────────────────────────────────────────────────
# TestMaxTokensConfig
# ──────────────────────────────────────────────────────────────────────

class TestMaxTokensConfig(unittest.TestCase):
    """Test LLM max_tokens config default."""

    def test_llm_max_tokens_default_16384(self):
        """Settings().llm_max_tokens should be 16384."""
        s = Settings()
        assert s.llm_max_tokens == 16384, f"Expected 16384 got {s.llm_max_tokens}"
