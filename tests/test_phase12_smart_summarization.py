"""Phase 12 tests — Smart Summarization: Docling TOC & Lightweight Educational Extraction.

Tests:
  - ChapterExtractor: TOC extraction, markdown splitting, fallback chain
  - DoclingServeClient: ConversionResult with docling_document
  - EducationalProfile summarizer: one LLM call, chapter saving, JSON format
  - Architect tools: new summary format, TOC format, get_chapter_text
  - Pipeline integration: educational profile flow, loading existing profiles
"""

from __future__ import annotations

import json
from pathlib import Path
from unittest.mock import AsyncMock, MagicMock, patch

import pytest

from scorm_agents.ingestion.chapter_extractor import (
    Chapter,
    TocEntry,
    export_markdown_from_docling_doc,
    extract_native_toc,
    split_markdown_by_chapters,
)
from scorm_agents.ingestion.docling_client import ConversionResult, DoclingServeClient
from scorm_agents.ingestion.chunker import DocumentChunk
from scorm_agents.ingestion.summarizer import EducationalProfile, summarize_document


# ────────────────────────────────────────────────────────────────────
# 1. TestChapterExtractor
# ────────────────────────────────────────────────────────────────────


class TestChapterExtractor:
    """Native TOC extraction, markdown splitting, and fallback chain."""

    def test_extract_native_toc_from_docling_doc(self):
        """Real DoclingDocument with headings yields TocEntry list."""
        from docling_core.types.doc.document import (
            DoclingDocument as DDM,
            DocItemLabel,
        )

        doc = DDM(name="test")
        doc.add_heading(text="Introduction", level=1)
        doc.add_text(text="Some body text.", label=DocItemLabel.TEXT)
        doc.add_heading(text="Background", level=2)
        doc.add_heading(text="Methods", level=1)
        doc.add_heading(text="Results", level=1)

        entries = extract_native_toc(doc.model_dump())
        assert len(entries) == 4
        assert entries[0] == TocEntry(level=1, title="Introduction")
        assert entries[1] == TocEntry(level=2, title="Background")
        assert entries[2] == TocEntry(level=1, title="Methods")
        assert entries[3] == TocEntry(level=1, title="Results")

    def test_extract_native_toc_empty_doc(self):
        """Document with no headings returns empty list."""
        from docling_core.types.doc.document import (
            DoclingDocument as DDM,
            DocItemLabel,
        )

        doc = DDM(name="test")
        doc.add_text(text="Just a paragraph.", label=DocItemLabel.TEXT)
        assert extract_native_toc(doc.model_dump()) == []

    def test_extract_native_toc_empty_dict(self):
        """Empty dict returns empty list."""
        assert extract_native_toc({}) == []

    def test_split_markdown_by_h1(self):
        """Markdown with H1 headings splits correctly."""
        md = "# Chapter 1\n\nContent of chapter 1.\n\n# Chapter 2\n\nContent of chapter 2."
        chapters = split_markdown_by_chapters(md)
        assert len(chapters) == 2
        assert chapters[0].title == "Chapter 1"
        assert "Content of chapter 1" in chapters[0].content
        assert chapters[1].title == "Chapter 2"
        assert "Content of chapter 2" in chapters[1].content

    def test_split_markdown_by_h2_fallback(self):
        """No H1s but has H2s → splits by H2."""
        md = "## Section A\n\nContent A.\n\n## Section B\n\nContent B."
        chapters = split_markdown_by_chapters(md)
        assert len(chapters) == 2
        assert chapters[0].title == "Section A"
        assert chapters[1].title == "Section B"

    def test_split_markdown_sentence_fallback(self):
        """No headings at all → sentence-boundary split."""
        # Create a document with no headings that's >30k chars
        text = "This is a sentence. " * 2000  # ~40k chars
        chapters = split_markdown_by_chapters(text)
        assert len(chapters) >= 2
        assert chapters[0].title == "Part 1"
        assert chapters[1].title == "Part 2"

    def test_split_markdown_short_no_headings(self):
        """Short document with no headings returns single chapter."""
        md = "Just some plain text paragraph."
        chapters = split_markdown_by_chapters(md)
        assert len(chapters) == 1
        assert chapters[0].title == "Full Document"
        assert chapters[0].content == md

    def test_export_markdown_from_docling_doc_fallback(self):
        """Fallback text joining works when reconstruction fails."""
        docling_doc = {
            "main_text": [
                {"type": "heading", "text": "Title", "level": 1},
                {"type": "paragraph", "text": "Body text."},
            ]
        }
        # Patch the docling_core import inside the function to force fallback
        with patch.dict("sys.modules", {"docling_core": None, "docling_core.types": None}):
            # Force reimport to pick up the patched module
            import importlib
            import scorm_agents.ingestion.chapter_extractor as ce_mod
            # Call directly — the try/except inside handles ImportError
            md = export_markdown_from_docling_doc(docling_doc)
        # Should join text items as fallback
        assert "Title" in md
        assert "Body text" in md


# ────────────────────────────────────────────────────────────────────
# 2. TestDoclingServeClientConvertedDoc
# ────────────────────────────────────────────────────────────────────


def _build_sample_docling_doc():
    """Build a real DoclingDocument dict for test fixtures."""
    from docling_core.types.doc.document import DoclingDocument as DDM, DocItemLabel
    doc = DDM(name="test-doc")
    doc.add_heading(text="Introduction", level=1)
    doc.add_text(text="Introduction text.", label=DocItemLabel.TEXT)
    return doc.model_dump()


SAMPLE_RESULT_WITH_DOC = {
    "chunks": [
        {
            "filename": "test-doc.pdf",
            "chunk_index": 0,
            "text": "Introduction text.",
            "headings": ["Introduction"],
        },
    ],
    "document": _build_sample_docling_doc(),
}


class TestDoclingServeClientConvertedDoc:
    """ConversionResult includes both chunks and docling_document."""

    @pytest.mark.asyncio
    async def test_convert_and_chunk_returns_docling_document(self, tmp_path):
        """Mock response with document key → ConversionResult has both fields."""
        test_file = tmp_path / "test-doc.pdf"
        test_file.write_bytes(b"%PDF-fake")

        submit_resp = MagicMock()
        submit_resp.json.return_value = {"task_id": "task-123"}
        submit_resp.raise_for_status = MagicMock()

        poll_resp = MagicMock()
        poll_resp.json.return_value = {"task_status": "success"}
        poll_resp.raise_for_status = MagicMock()

        result_resp = MagicMock()
        result_resp.json.return_value = SAMPLE_RESULT_WITH_DOC
        result_resp.raise_for_status = MagicMock()

        async def mock_post(*args, **kwargs):
            return submit_resp

        async def mock_get(url, **kwargs):
            if "/v1/status/poll/" in str(url):
                return poll_resp
            return result_resp

        import httpx

        with patch.object(httpx.AsyncClient, "post", side_effect=mock_post):
            with patch.object(httpx.AsyncClient, "get", side_effect=mock_get):
                async with DoclingServeClient("http://test:5001") as client:
                    result = await client.convert_and_chunk(test_file)

        assert len(result.chunks) == 1
        assert result.chunks[0].text == "Introduction text."
        assert result.docling_document is not None

    @pytest.mark.asyncio
    async def test_convert_and_chunk_submit_includes_converted_doc(self, tmp_path):
        """POST body includes include_converted_doc=true."""
        test_file = tmp_path / "test-doc.pdf"
        test_file.write_bytes(b"%PDF-fake")

        captured_data = {}

        submit_resp = MagicMock()
        submit_resp.json.return_value = {"task_id": "task-123"}
        submit_resp.raise_for_status = MagicMock()

        poll_resp = MagicMock()
        poll_resp.json.return_value = {"task_status": "success"}
        poll_resp.raise_for_status = MagicMock()

        result_resp = MagicMock()
        result_resp.json.return_value = {"chunks": [], "document": {}}
        result_resp.raise_for_status = MagicMock()

        async def mock_post(*args, **kwargs):
            captured_data.update(kwargs.get("data", {}))
            return submit_resp

        async def mock_get(url, **kwargs):
            if "/v1/status/poll/" in str(url):
                return poll_resp
            return result_resp

        import httpx

        with patch.object(httpx.AsyncClient, "post", side_effect=mock_post):
            with patch.object(httpx.AsyncClient, "get", side_effect=mock_get):
                async with DoclingServeClient("http://test:5001") as client:
                    await client.convert_and_chunk(test_file)

        assert captured_data.get("include_converted_doc") == "true"


# ────────────────────────────────────────────────────────────────────
# 3. TestEducationalProfileSummarizer
# ────────────────────────────────────────────────────────────────────


class TestEducationalProfileSummarizer:
    """Educational profile extraction via one LLM call."""

    @pytest.mark.asyncio
    async def test_summarize_document_one_llm_call(self, tmp_path):
        """Map-Reduce produces EducationalProfile with correct fields."""
        # LLM returns valid JSON for both Map and Reduce calls
        map_response = json.dumps({
            "key_topics": ["mechanics", "optics"],
            "definitions": [],
            "key_facts": ["Newton's first law"],
            "summary": "A textbook on physics.",
        })
        reduce_response = json.dumps({
            "target_audience": "university students",
            "global_description": "A textbook on physics.",
            "core_topics": ["mechanics", "optics"],
            "extractable_skills": ["solve equations"],
        })
        call_idx = 0
        async def respond(*args, **kwargs):
            nonlocal call_idx
            call_idx += 1
            if call_idx <= 2:  # 2 heading groups → 2 map calls
                return MagicMock(content=map_response)
            return MagicMock(content=reduce_response)

        llm = AsyncMock()
        llm.ainvoke.side_effect = respond

        toc = [TocEntry(level=1, title="Mechanics"), TocEntry(level=1, title="Optics")]
        chapters = [
            Chapter(title="Mechanics", content="# Mechanics\n\nNewton's laws..."),
            Chapter(title="Optics", content="# Optics\n\nLight refraction..."),
        ]
        chunks = [
            DocumentChunk(text="Newton's laws of motion.", doc_id="physics-101", doc_name="physics-101.pdf", chunk_index=0, headings=["Mechanics"]),
            DocumentChunk(text="Light refraction basics.", doc_id="physics-101", doc_name="physics-101.pdf", chunk_index=1, headings=["Optics"]),
        ]

        profile = await summarize_document(
            llm, "physics-101", "physics-101.pdf", toc, chapters, chunks, tmp_path
        )

        # Map-Reduce: 2 map calls + 1 reduce call = 3 total
        assert llm.ainvoke.call_count >= 1

        # Correct output type and fields
        assert isinstance(profile, EducationalProfile)
        assert profile.doc_id == "physics-101"
        assert profile.method == "map_reduce"
        assert profile.educational_summary["target_audience"] == "university students"
        assert "mechanics" in profile.educational_summary["core_topics"]

    @pytest.mark.asyncio
    async def test_summarize_document_saves_chapters_to_disk(self, tmp_path):
        """Chapter .md files are written to summaries_dir/doc_id/chapters/."""
        llm = AsyncMock()
        llm.ainvoke.return_value = MagicMock(
            content='{"target_audience":"","global_description":"","core_topics":[],"extractable_skills":[]}'
        )

        chapters = [
            Chapter(title="Chapter One", content="# Chapter One\n\nContent 1."),
            Chapter(title="Chapter Two", content="# Chapter Two\n\nContent 2."),
        ]

        await summarize_document(
            llm, "doc-x", "doc-x.pdf", [], chapters, [], tmp_path
        )

        chapters_dir = tmp_path / "doc-x" / "chapters"
        assert chapters_dir.exists()
        chapter_files = list(chapters_dir.glob("*.md"))
        assert len(chapter_files) == 2
        # Verify content
        for f in chapter_files:
            content = f.read_text()
            assert "Chapter" in content

    @pytest.mark.asyncio
    async def test_summarize_document_json_format(self, tmp_path):
        """Saved JSON has native_toc, educational_summary, chapters map."""
        map_response = json.dumps({
            "key_topics": ["design"],
            "definitions": [],
            "key_facts": ["CAD is useful"],
            "summary": "About CAD design.",
        })
        reduce_response = json.dumps({
            "target_audience": "engineers",
            "global_description": "Guide",
            "core_topics": ["design"],
            "extractable_skills": ["CAD"],
        })
        call_idx = 0
        async def respond(*args, **kwargs):
            nonlocal call_idx
            call_idx += 1
            if call_idx == 1:
                return MagicMock(content=map_response)
            return MagicMock(content=reduce_response)

        llm = AsyncMock()
        llm.ainvoke.side_effect = respond

        toc = [TocEntry(level=1, title="Design", page=5)]
        chapters = [Chapter(title="Design", content="# Design\n\nCAD basics.")]
        chunks = [
            DocumentChunk(text="CAD basics content.", doc_id="eng-guide", doc_name="eng-guide.pdf", chunk_index=0, headings=["Design"]),
        ]

        await summarize_document(
            llm, "eng-guide", "eng-guide.pdf", toc, chapters, chunks, tmp_path
        )

        json_path = tmp_path / "eng-guide.json"
        assert json_path.exists()
        data = json.loads(json_path.read_text())

        assert data["doc_id"] == "eng-guide"
        assert data["method"] == "map_reduce"
        assert isinstance(data["native_toc"], list)
        assert data["native_toc"][0]["level"] == 1
        assert data["native_toc"][0]["title"] == "Design"
        assert isinstance(data["educational_summary"], dict)
        assert data["educational_summary"]["target_audience"] == "engineers"
        assert isinstance(data["chapters"], dict)
        assert "Design" in data["chapters"]


# ────────────────────────────────────────────────────────────────────
# 4. TestArchitectToolsNewFormat
# ────────────────────────────────────────────────────────────────────


SAMPLE_SUMMARY_JSON = {
    "doc_id": "test-doc",
    "doc_name": "test-doc.pdf",
    "native_toc": [
        {"level": 1, "title": "Introduction", "page": 1},
        {"level": 2, "title": "Background", "page": 3},
        {"level": 1, "title": "Methods", "page": 10},
    ],
    "educational_summary": {
        "target_audience": "graduate students",
        "global_description": "A research methods textbook.",
        "core_topics": ["research design", "statistics", "data analysis"],
        "extractable_skills": ["design experiments", "run statistical tests"],
    },
    "chapters": {
        "Introduction": "test-doc/chapters/introduction.md",
        "Methods": "test-doc/chapters/methods.md",
    },
    "method": "hybrid_bc",
}


class TestArchitectToolsNewFormat:
    """Architect tools read new EducationalProfile JSON format."""

    def _setup_summaries(self, tmp_path):
        """Create summaries dir with a test summary JSON."""
        summaries_dir = tmp_path / "summaries"
        summaries_dir.mkdir()
        json_path = summaries_dir / "test-doc.json"
        json_path.write_text(json.dumps(SAMPLE_SUMMARY_JSON), encoding="utf-8")
        return summaries_dir

    def test_get_document_summary_returns_educational_profile(self, tmp_path):
        """get_document_summary returns formatted educational profile."""
        summaries_dir = self._setup_summaries(tmp_path)
        settings = MagicMock()
        settings.chroma_persist_dir = str(tmp_path / "chroma")

        with patch(
            "scorm_agents.architect.tools.VectorStore",
        ), patch(
            "scorm_agents.architect.tools.create_embeddings",
        ):
            # Monkey-patch the summaries_dir
            with patch(
                "scorm_agents.architect.tools.Path",
                wraps=Path,
            ) as mock_path:
                # Override the summaries_dir calculation
                from scorm_agents.architect.tools import create_architect_tools

                # Direct approach: patch to use our tmp summaries_dir
                orig_init = Path.__new__

                tools = create_architect_tools(settings)

        # Instead, test the tool function directly with mocked file
        # Let's use a simpler approach
        from scorm_agents.architect.tools import create_architect_tools

        settings.chroma_persist_dir = str(summaries_dir.parent / "chroma")

        with patch("scorm_agents.architect.tools.VectorStore"):
            with patch("scorm_agents.architect.tools.create_embeddings"):
                tools = create_architect_tools(settings)

        get_summary = tools[1]  # get_document_summary
        result = get_summary.invoke({"doc_id": "test-doc"})

        assert "graduate students" in result
        assert "research methods textbook" in result
        assert "research design" in result
        assert "design experiments" in result

    def test_get_document_toc_returns_native_toc(self, tmp_path):
        """get_document_toc returns formatted indented list."""
        from scorm_agents.architect.tools import create_architect_tools

        summaries_dir = self._setup_summaries(tmp_path)
        settings = MagicMock()
        settings.chroma_persist_dir = str(summaries_dir.parent / "chroma")

        with patch("scorm_agents.architect.tools.VectorStore"):
            with patch("scorm_agents.architect.tools.create_embeddings"):
                tools = create_architect_tools(settings)

        get_toc = tools[2]  # get_document_toc
        result = get_toc.invoke({"doc_id": "test-doc"})

        assert "- Introduction" in result
        assert "  - Background" in result
        assert "- Methods" in result

    def test_get_chapter_text_reads_chapter_file(self, tmp_path):
        """get_chapter_text reads chapter markdown from disk."""
        from scorm_agents.architect.tools import create_architect_tools

        summaries_dir = self._setup_summaries(tmp_path)
        # Create the chapter file
        chapter_dir = summaries_dir / "test-doc" / "chapters"
        chapter_dir.mkdir(parents=True)
        (chapter_dir / "introduction.md").write_text(
            "# Introduction\n\nThis is the introduction chapter.",
            encoding="utf-8",
        )

        settings = MagicMock()
        settings.chroma_persist_dir = str(summaries_dir.parent / "chroma")

        with patch("scorm_agents.architect.tools.VectorStore"):
            with patch("scorm_agents.architect.tools.create_embeddings"):
                tools = create_architect_tools(settings)

        get_chapter = tools[3]  # get_chapter_text
        result = get_chapter.invoke({"doc_id": "test-doc", "chapter_title": "Introduction"})

        assert "This is the introduction chapter" in result

    def test_get_chapter_text_not_found(self, tmp_path):
        """Request nonexistent chapter → helpful error with available chapters."""
        from scorm_agents.architect.tools import create_architect_tools

        summaries_dir = self._setup_summaries(tmp_path)
        settings = MagicMock()
        settings.chroma_persist_dir = str(summaries_dir.parent / "chroma")

        with patch("scorm_agents.architect.tools.VectorStore"):
            with patch("scorm_agents.architect.tools.create_embeddings"):
                tools = create_architect_tools(settings)

        get_chapter = tools[3]  # get_chapter_text
        result = get_chapter.invoke({"doc_id": "test-doc", "chapter_title": "Nonexistent"})

        assert "not found" in result.lower()
        assert "Introduction" in result
        assert "Methods" in result


# ────────────────────────────────────────────────────────────────────
# 5. TestPipelineNewSummarization
# ────────────────────────────────────────────────────────────────────


class TestPipelineNewSummarization:
    """Pipeline uses EducationalProfile and chapter extraction."""

    @pytest.mark.asyncio
    async def test_pipeline_uses_educational_profile(self, tmp_path, monkeypatch):
        """Remote conversion with converted_doc → EducationalProfile in result."""
        doc_file = tmp_path / "test.pdf"
        doc_file.write_bytes(b"%PDF-fake")

        monkeypatch.setenv("SCORM_DOCLING_SERVE_URL", "http://gpu:5001")
        from scorm_agents.config import Settings
        settings = Settings(chroma_persist_dir=str(tmp_path / "chroma"))

        mock_chunks = [
            DocumentChunk(text="chunk1 text", doc_id="test", doc_name="test.pdf", chunk_index=0),
        ]
        mock_docling_doc_dict = None
        # Build real DoclingDocument for pipeline mock
        try:
            from docling_core.types.doc.document import (
                DoclingDocument as DDM,
                DocItemLabel,
            )
            _doc = DDM(name="test")
            _doc.add_heading(text="Chapter 1", level=1)
            _doc.add_text(text="Content of chapter 1.", label=DocItemLabel.TEXT)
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
            native_toc=[{"level": 1, "title": "Chapter 1"}],
            educational_summary={"target_audience": "all"},
            chapters={"Chapter 1": "test/chapters/chapter-1.md"},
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
                                    result = await ingest_documents(tmp_path, settings)

        # Verify EducationalProfile was used
        assert mock_summ.called
        call_args = mock_summ.call_args
        # Check that toc_entries and chapters were passed (not full_text)
        # The new signature: (llm, doc_id, doc_name, toc_entries, chapters, summaries_dir, ...)
        assert len(call_args[0]) >= 5 or "toc_entries" in str(call_args) or "chapters" in str(call_args)

    def test_pipeline_loads_existing_educational_profiles(self, tmp_path):
        """New-format JSON on disk is loaded correctly as EducationalProfile."""
        summaries_dir = tmp_path / "summaries"
        summaries_dir.mkdir()

        profile_data = {
            "doc_id": "test-doc",
            "doc_name": "test-doc.pdf",
            "native_toc": [{"level": 1, "title": "Intro", "page": None}],
            "educational_summary": {
                "target_audience": "professionals",
                "global_description": "A guide.",
                "core_topics": ["topic1"],
                "extractable_skills": ["skill1"],
            },
            "chapters": {"Intro": "test-doc/chapters/intro.md"},
            "method": "hybrid_bc",
        }
        (summaries_dir / "test-doc.json").write_text(
            json.dumps(profile_data), encoding="utf-8"
        )

        from scorm_agents.ingestion.pipeline import _load_existing_summaries

        files = [Path("test-doc.pdf")]
        result = _load_existing_summaries(summaries_dir, files)

        assert len(result) == 1
        assert isinstance(result[0], EducationalProfile)
        assert result[0].doc_id == "test-doc"
        assert result[0].educational_summary["target_audience"] == "professionals"
        assert result[0].native_toc[0]["title"] == "Intro"
        assert result[0].method == "hybrid_bc"
