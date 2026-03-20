"""Phase 3 tests — Hierarchical Summarization.

Tests:
  - Chunk grouping: group by heading[0], __no_heading__ sentinel, skip bibliography
  - Map phase: parallel per-heading LLM summaries, concurrency, error handling
  - Reduce phase: heading summaries → educational profile
  - Full flow: summarize_document() with Hybrid B+C single-shot
  - Pipeline integration: chunks passed to summarizer
"""

from __future__ import annotations

import asyncio
import json
from unittest.mock import AsyncMock, MagicMock

import pytest

from scorm_agents.ingestion.chapter_extractor import Chapter, TocEntry
from scorm_agents.ingestion.chunker import DocumentChunk
from scorm_agents.ingestion.summarizer import (
    CHAPTER_INTRO_MAX_CHARS,
    EducationalProfile,
    HeadingSummary,
    _extract_chapter_intros,
    _group_chunks_by_heading,
    _map_heading_summaries,
    _reduce_to_profile,
    summarize_document,
)


# ────────────────────────────────────────────────────────────────────
# Helpers
# ────────────────────────────────────────────────────────────────────

def _make_chunk(text: str, headings: list[str] | None = None, idx: int = 0) -> DocumentChunk:
    return DocumentChunk(
        text=text,
        doc_id="test-doc",
        doc_name="test-doc.pdf",
        chunk_index=idx,
        headings=headings or [],
    )


def _make_llm_mock(response_json: dict) -> AsyncMock:
    """Create an AsyncMock LLM that returns JSON content."""
    llm = AsyncMock()
    llm.ainvoke.return_value = MagicMock(
        content=json.dumps(response_json, ensure_ascii=False)
    )
    return llm


# ────────────────────────────────────────────────────────────────────
# 1. TestChunkGrouping
# ────────────────────────────────────────────────────────────────────


class TestChunkGrouping:
    """Unit tests for _group_chunks_by_heading()."""

    def test_groups_by_heading_0(self):
        """Chunks with different headings[0] go to separate groups."""
        chunks = [
            _make_chunk("text-a", ["Introduction"], 0),
            _make_chunk("text-b", ["Introduction"], 1),
            _make_chunk("text-c", ["Methods"], 2),
        ]
        groups = _group_chunks_by_heading(chunks)
        assert len(groups) == 2
        assert len(groups["Introduction"]) == 2
        assert len(groups["Methods"]) == 1

    def test_no_heading_sentinel(self):
        """Chunks with empty headings go under '__no_heading__'."""
        chunks = [
            _make_chunk("orphan-1", [], 0),
            _make_chunk("orphan-2", [], 1),
        ]
        groups = _group_chunks_by_heading(chunks)
        assert "__no_heading__" in groups
        assert len(groups["__no_heading__"]) == 2

    def test_skip_bibliography(self):
        """Chunks with heading 'Библиография' or 'References' are skipped."""
        chunks = [
            _make_chunk("intro-text", ["Introduction"], 0),
            _make_chunk("bib-text", ["Библиография"], 1),
            _make_chunk("ref-text", ["References"], 2),
        ]
        groups = _group_chunks_by_heading(chunks)
        assert len(groups) == 1
        assert "Introduction" in groups
        assert "Библиография" not in groups
        assert "References" not in groups

    def test_skip_is_case_insensitive(self):
        """'REFERENCES' and 'references' are both skipped."""
        chunks = [
            _make_chunk("text", ["REFERENCES"], 0),
            _make_chunk("text2", ["  references  "], 1),
            _make_chunk("keep", ["Results"], 2),
        ]
        groups = _group_chunks_by_heading(chunks)
        assert "Results" in groups
        assert "REFERENCES" not in groups
        assert len(groups) == 1


# ────────────────────────────────────────────────────────────────────
# 2. TestMapPhase
# ────────────────────────────────────────────────────────────────────


class TestMapPhase:
    """Async tests for _map_heading_summaries()."""

    @pytest.mark.asyncio
    async def test_map_produces_heading_summaries(self):
        """Mock LLM returns JSON → list[HeadingSummary]."""
        llm = _make_llm_mock({
            "key_topics": ["physics", "motion"],
            "definitions": [{"term": "Force", "definition": "F=ma"}],
            "key_facts": ["Newton's first law"],
            "summary": "An introduction to mechanics.",
        })

        groups = {
            "Introduction": [_make_chunk("intro text", ["Introduction"], 0)],
        }
        result = await _map_heading_summaries(llm, groups, concurrency=2)

        assert len(result) == 1
        assert isinstance(result[0], HeadingSummary)
        assert result[0].heading == "Introduction"
        assert result[0].chunk_count == 1
        assert "physics" in result[0].key_topics
        assert result[0].summary == "An introduction to mechanics."

    @pytest.mark.asyncio
    async def test_map_respects_concurrency(self):
        """Verify semaphore bounds via measuring overlap."""
        max_concurrent = 0
        current_concurrent = 0
        lock = asyncio.Lock()

        original_ainvoke = AsyncMock()

        async def slow_ainvoke(*args, **kwargs):
            nonlocal max_concurrent, current_concurrent
            async with lock:
                current_concurrent += 1
                max_concurrent = max(max_concurrent, current_concurrent)
            await asyncio.sleep(0.05)
            async with lock:
                current_concurrent -= 1
            return MagicMock(content='{"key_topics":[],"definitions":[],"key_facts":[],"summary":"ok"}')

        llm = AsyncMock()
        llm.ainvoke.side_effect = slow_ainvoke

        groups = {f"Heading-{i}": [_make_chunk(f"text-{i}", [f"Heading-{i}"], i)] for i in range(6)}

        result = await _map_heading_summaries(llm, groups, concurrency=2)

        assert len(result) == 6
        assert max_concurrent <= 2, f"Max concurrent was {max_concurrent}, expected ≤ 2"

    @pytest.mark.asyncio
    async def test_map_handles_parse_failure(self):
        """Mock LLM returns invalid JSON → partial results, no crash."""
        call_count = 0

        async def mixed_response(*args, **kwargs):
            nonlocal call_count
            call_count += 1
            if call_count == 1:
                return MagicMock(content='{"key_topics":["topic"],"definitions":[],"key_facts":[],"summary":"good"}')
            else:
                # Return malformed JSON that still parses via fallback
                return MagicMock(content='not json at all []]]')

        llm = AsyncMock()
        llm.ainvoke.side_effect = mixed_response

        groups = {
            "Good": [_make_chunk("good text", ["Good"], 0)],
            "Bad": [_make_chunk("bad text", ["Bad"], 1)],
        }
        result = await _map_heading_summaries(llm, groups, concurrency=5)

        # Both should succeed — the bad one gets fallback defaults from _parse_json_response
        assert len(result) == 2


# ────────────────────────────────────────────────────────────────────
# 3. TestReducePhase
# ────────────────────────────────────────────────────────────────────


class TestReducePhase:
    """Async tests for _reduce_to_profile()."""

    @pytest.mark.asyncio
    async def test_reduce_produces_educational_profile(self):
        """Mock LLM → dict with expected keys."""
        llm = _make_llm_mock({
            "target_audience": "graduate students",
            "global_description": "A comprehensive textbook.",
            "core_topics": ["physics", "engineering"],
            "extractable_skills": ["problem solving", "analysis"],
            "key_terms_glossary": [{"term": "Force", "definition": "F=ma"}],
        })

        heading_summaries = [
            HeadingSummary(heading="Introduction", chunk_count=3, key_topics=["physics"], summary="Intro."),
            HeadingSummary(heading="Methods", chunk_count=5, key_topics=["engineering"], summary="Methods."),
        ]

        result = await _reduce_to_profile(llm, "test-doc.pdf", heading_summaries)

        assert isinstance(result, dict)
        assert result["target_audience"] == "graduate students"
        assert "physics" in result["core_topics"]
        assert "problem solving" in result["extractable_skills"]


# ────────────────────────────────────────────────────────────────────
# 4. TestSummarizeDocumentHybridBC
# ────────────────────────────────────────────────────────────────────


class TestSummarizeDocumentHybridBC:
    """Async tests for the reverted summarize_document() (Hybrid B+C)."""

    def _make_hybrid_bc_llm(self):
        """LLM that returns a single valid JSON response for Hybrid B+C."""
        llm = AsyncMock()
        llm.ainvoke.return_value = MagicMock(
            content=json.dumps({
                "target_audience": "students",
                "global_description": "An educational document.",
                "core_topics": ["t1"],
                "extractable_skills": ["s1"],
            })
        )
        return llm

    @pytest.mark.asyncio
    async def test_full_hybrid_bc_flow(self, tmp_path):
        """Provide chapters + TOC → 1 LLM call → EducationalProfile with method='hybrid_bc'."""
        llm = self._make_hybrid_bc_llm()
        chunks = [_make_chunk("Some content about physics.", ["Introduction"], 0)]
        chapters = [Chapter(title="Introduction", content="# Introduction\n\nSome content.")]
        toc = [TocEntry(level=1, title="Introduction")]

        profile = await summarize_document(
            llm, "doc-1", "doc-1.pdf", toc, chapters, chunks, tmp_path, concurrency=5,
        )

        assert isinstance(profile, EducationalProfile)
        assert profile.doc_id == "doc-1"
        assert profile.method == "hybrid_bc"
        assert profile.educational_summary["target_audience"] == "students"
        assert llm.ainvoke.call_count == 1

    @pytest.mark.asyncio
    async def test_profile_json_has_empty_heading_summaries(self, tmp_path):
        """Profile JSON includes heading_summaries as empty list."""
        llm = self._make_hybrid_bc_llm()
        chunks = [_make_chunk("Content.", ["Section A"], 0)]
        chapters = []

        await summarize_document(
            llm, "doc-pj", "doc-pj.pdf", [], chapters, chunks, tmp_path, concurrency=5,
        )

        profile_path = tmp_path / "doc-pj.json"
        assert profile_path.exists()
        data = json.loads(profile_path.read_text())
        assert "heading_summaries" in data
        assert isinstance(data["heading_summaries"], list)
        assert len(data["heading_summaries"]) == 0

    @pytest.mark.asyncio
    async def test_no_heading_summaries_file_created(self, tmp_path):
        """No {doc_id}_heading_summaries.json file should be created."""
        llm = self._make_hybrid_bc_llm()
        chunks = [_make_chunk("Content.", ["Chapter 1"], 0)]
        chapters = [Chapter(title="Chapter 1", content="# Chapter 1\n\nContent.")]

        await summarize_document(
            llm, "doc-hs", "doc-hs.pdf", [], chapters, chunks, tmp_path, concurrency=5,
        )

        hs_path = tmp_path / "doc-hs_heading_summaries.json"
        assert not hs_path.exists()

    @pytest.mark.asyncio
    async def test_backward_compatible_profile(self, tmp_path):
        """Profile JSON still has educational_summary, native_toc, chapters."""
        llm = self._make_hybrid_bc_llm()
        chunks = [_make_chunk("Content.", ["Intro"], 0)]
        chapters = [Chapter(title="Intro", content="# Intro\n\nContent.")]
        toc = [TocEntry(level=1, title="Intro", page=1)]

        await summarize_document(
            llm, "doc-bc", "doc-bc.pdf", toc, chapters, chunks, tmp_path, concurrency=5,
        )

        data = json.loads((tmp_path / "doc-bc.json").read_text())
        assert "educational_summary" in data
        assert "native_toc" in data
        assert "chapters" in data
        assert data["native_toc"][0]["title"] == "Intro"
        assert data["method"] == "hybrid_bc"

    @pytest.mark.asyncio
    async def test_empty_chapters_and_toc(self, tmp_path):
        """Empty chapters=[] and toc=[] still produce a valid profile."""
        llm = self._make_hybrid_bc_llm()

        profile = await summarize_document(
            llm, "doc-empty", "doc-empty.pdf", [], [], [], tmp_path, concurrency=5,
        )

        assert isinstance(profile, EducationalProfile)
        assert profile.method == "hybrid_bc"
        assert profile.educational_summary["target_audience"] == "students"
        assert llm.ainvoke.call_count == 1


# ────────────────────────────────────────────────────────────────────
# 5. TestPipelineIntegration
# ────────────────────────────────────────────────────────────────────


class TestPipelineIntegration:
    """Integration: pipeline passes chunks to summarizer."""

    @pytest.mark.asyncio
    async def test_pipeline_passes_chunks_to_summarizer(self, tmp_path, monkeypatch):
        """Mock summarize_document, verify chunks arg is passed."""
        from unittest.mock import patch

        from scorm_agents.config import Settings
        from scorm_agents.ingestion.docling_client import ConversionResult, DoclingServeClient

        doc_file = tmp_path / "test.pdf"
        doc_file.write_bytes(b"%PDF-fake")

        monkeypatch.setenv("SCORM_DOCLING_SERVE_URL", "http://gpu:5001")
        settings = Settings(chroma_persist_dir=str(tmp_path / "chroma"))

        mock_chunks = [
            DocumentChunk(text="chunk-text", doc_id="test", doc_name="test.pdf", chunk_index=0, headings=["H1"]),
        ]

        try:
            from docling_core.types.doc.document import DoclingDocument as DDM, DocItemLabel
            _doc = DDM(name="test")
            _doc.add_heading(text="H1", level=1)
            _doc.add_text(text="Content.", label=DocItemLabel.TEXT)
            mock_docling_doc_dict = _doc.model_dump()
        except Exception:
            mock_docling_doc_dict = {}

        mock_client = AsyncMock(spec=DoclingServeClient)
        mock_client.health_check.return_value = True
        mock_client.convert_and_chunk.return_value = ConversionResult(
            chunks=mock_chunks, docling_document=mock_docling_doc_dict,
        )
        mock_client.__aenter__ = AsyncMock(return_value=mock_client)
        mock_client.__aexit__ = AsyncMock(return_value=False)

        mock_profile = EducationalProfile(
            doc_id="test", doc_name="test.pdf",
            method="hybrid_bc",
        )

        with patch("scorm_agents.ingestion.pipeline.DoclingServeClient", return_value=mock_client):
            with patch("scorm_agents.ingestion.pipeline.discover_documents", return_value=[doc_file]):
                with patch("scorm_agents.ingestion.pipeline.VectorStore") as mock_store_cls:
                    mock_store = MagicMock()
                    mock_store.has_document.return_value = False
                    mock_store.count.return_value = 1
                    mock_store_cls.return_value = mock_store

                    with patch("scorm_agents.ingestion.pipeline.embed_chunks", new_callable=AsyncMock) as mock_embed:
                        mock_embed.return_value = [[0.1] * 768]

                        with patch("scorm_agents.ingestion.pipeline.summarize_document", new_callable=AsyncMock) as mock_summ:
                            mock_summ.return_value = mock_profile

                            with patch("scorm_agents.ingestion.pipeline.create_embeddings"):
                                with patch("scorm_agents.ingestion.pipeline.create_llm"):
                                    from scorm_agents.ingestion.pipeline import ingest_documents
                                    await ingest_documents(tmp_path, settings)

        # Verify the chunks argument was passed
        assert mock_summ.called
        call_args = mock_summ.call_args
        # New signature: (llm, doc_id, doc_name, toc_entries, chapters, chunks, summaries_dir, ...)
        # chunks is the 6th positional arg (index 5)
        positional_args = call_args[0]
        assert len(positional_args) >= 7, f"Expected ≥7 positional args, got {len(positional_args)}"
        # The 6th arg (index 5) should be the chunks list
        passed_chunks = positional_args[5]
        assert isinstance(passed_chunks, list)
        assert len(passed_chunks) == 1
        assert passed_chunks[0].text == "chunk-text"


# ────────────────────────────────────────────────────────────────────
# 6. TestExtractChapterIntros
# ────────────────────────────────────────────────────────────────────


class TestExtractChapterIntros:
    """Unit tests for _extract_chapter_intros() inclusive threshold logic."""

    def test_inclusive_threshold(self):
        """3 chunks of 700+600+800 chars → all 3 included (total 2100 > 2000)."""
        chunks = [
            _make_chunk("A" * 700, ["Ch1"], 0),
            _make_chunk("B" * 600, ["Ch1"], 1),
            _make_chunk("C" * 800, ["Ch1"], 2),
        ]
        chapters = [Chapter(title="Ch1", content="# Ch1\n\nSome content.")]

        intros = _extract_chapter_intros(chapters, chunks)

        assert len(intros) == 1
        title, text = intros[0]
        assert title == "Ch1"
        # All 3 chunks included: 700 < 2000, 1300 < 2000, 2100 >= 2000 → stop
        assert "A" * 700 in text
        assert "B" * 600 in text
        assert "C" * 800 in text

    def test_single_chunk_over_limit(self):
        """1 chunk of 3000 chars → included (always at least 1)."""
        chunks = [
            _make_chunk("X" * 3000, ["Big"], 0),
        ]
        chapters = [Chapter(title="Big", content="# Big\n\nContent.")]

        intros = _extract_chapter_intros(chapters, chunks)

        assert len(intros) == 1
        _, text = intros[0]
        assert len(text) == 3000

    def test_stops_after_exceeding(self):
        """5 chunks of 500 each → 4 included (2000 >= 2000), 5th excluded."""
        chunks = [
            _make_chunk("W" * 500, ["Multi"], i) for i in range(5)
        ]
        chapters = [Chapter(title="Multi", content="# Multi\n\nContent.")]

        intros = _extract_chapter_intros(chapters, chunks)

        assert len(intros) == 1
        _, text = intros[0]
        # 500+500+500+500 = 2000 >= 2000 → stop at 4th
        # Each chunk is joined with "\n\n", so 4 chunks = 4*500 + 3*2 = 2006 total text length
        parts = text.split("\n\n")
        assert len(parts) == 4

    def test_fallback_no_chunks(self):
        """Chapter with content but no matching chunks → character-based slicing."""
        body = "S" * 3000
        chapters = [Chapter(title="Orphan", content=f"# Orphan\n\n{body}")]
        # No chunks provided
        intros = _extract_chapter_intros(chapters, chunks=None)

        assert len(intros) == 1
        _, text = intros[0]
        assert len(text) <= CHAPTER_INTRO_MAX_CHARS
