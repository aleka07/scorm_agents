"""Phase 7 tests — Agentic Retrieval & Anti-Exhaustive-Read.

Tests:
  - TestArchitectConfig: new guardrail settings defaults (1 test)
  - TestArchitectPrompt: search-first mandate in SYSTEM_PROMPT (1 test)
  - TestArchitectToolDocstrings: WARNING + PRIMARY docstrings (2 tests)
  - TestArchitectChapterLimit: per-doc chapter read guard (1 test)
  - TestArchitectRecursionLimit: recursion_limit in run_architect config (1 test)
  - TestWriterToolsCreation: 3 tools returned (1 test)
  - TestWriterChapterDedup: search_chunks dedup against chapter text (1 test)
  - TestWriterChapterLimit: per-doc chapter read guard (1 test)
  - TestWriteLessonReAct: write_lesson uses create_react_agent (1 test)

Total: 10 tests
"""

import asyncio
import json
import os
import unittest
from pathlib import Path
from unittest.mock import AsyncMock, MagicMock, patch

import pytest

from scorm_agents.config import Settings


# ────────────────────────────────────────────────────────────────────
# 1. TestArchitectConfig
# ────────────────────────────────────────────────────────────────────

class TestArchitectConfig(unittest.TestCase):
    """Settings has 4 new agent guardrail fields with correct defaults."""

    def test_architect_config_defaults(self):
        """Settings defaults: 30, 5, 20, 3."""
        s = Settings()
        assert s.architect_recursion_limit == 30
        assert s.architect_max_chapters_per_doc == 5
        assert s.writer_recursion_limit == 30
        assert s.writer_max_chapters_per_doc == 5


# ────────────────────────────────────────────────────────────────────
# 2. TestArchitectPrompt
# ────────────────────────────────────────────────────────────────────

class TestArchitectPrompt(unittest.TestCase):
    """Architect SYSTEM_PROMPT contains Search-First Strategy section."""

    def test_architect_system_prompt_search_first(self):
        """SYSTEM_PROMPT has Search-First Strategy, CORRECT/WRONG workflows."""
        from scorm_agents.architect.agent import SYSTEM_PROMPT

        assert "Search-First Strategy" in SYSTEM_PROMPT
        assert "CORRECT workflow" in SYSTEM_PROMPT
        assert "WRONG workflow" in SYSTEM_PROMPT


# ────────────────────────────────────────────────────────────────────
# 3. TestArchitectToolDocstrings
# ────────────────────────────────────────────────────────────────────

class TestArchitectToolDocstrings(unittest.TestCase):
    """get_chapter_text has WARNING, search_documents has PRIMARY TOOL."""

    @patch("scorm_agents.architect.tools.create_embeddings")
    @patch("scorm_agents.architect.tools.VectorStore")
    def test_architect_get_chapter_text_warning_docstring(self, mock_store, mock_emb):
        """get_chapter_text description contains WARNING and HIGH TOKEN COST."""
        from scorm_agents.architect.tools import create_architect_tools

        tools = create_architect_tools(Settings())
        chap_tool = [t for t in tools if t.name == "get_chapter_text"][0]
        assert "WARNING" in chap_tool.description
        assert "HIGH TOKEN COST" in chap_tool.description

    @patch("scorm_agents.architect.tools.create_embeddings")
    @patch("scorm_agents.architect.tools.VectorStore")
    def test_architect_search_documents_primary_docstring(self, mock_store, mock_emb):
        """search_documents description contains PRIMARY TOOL."""
        from scorm_agents.architect.tools import create_architect_tools

        tools = create_architect_tools(Settings())
        search_tool = [t for t in tools if t.name == "search_documents"][0]
        assert "PRIMARY TOOL" in search_tool.description


# ────────────────────────────────────────────────────────────────────
# 4. TestArchitectChapterLimit
# ────────────────────────────────────────────────────────────────────

class TestArchitectChapterLimit(unittest.TestCase):
    """get_chapter_text enforces per-doc call limit."""

    @patch("scorm_agents.architect.tools.create_embeddings")
    @patch("scorm_agents.architect.tools.VectorStore")
    def test_architect_chapter_read_limit(self, mock_store, mock_emb, tmp_path=None):
        """After max_chapters reads, get_chapter_text returns limit message."""
        from scorm_agents.architect.tools import create_architect_tools

        if tmp_path is None:
            import tempfile
            tmp_path = Path(tempfile.mkdtemp())

        max_chaps = 3
        # Create summaries dir with fake doc
        summaries_dir = tmp_path / "summaries"
        summaries_dir.mkdir(parents=True, exist_ok=True)

        # Create chapter files
        chapters = {}
        for i in range(6):
            ch_name = f"Chapter {i}"
            ch_file = f"test-doc/{ch_name}.md"
            ch_path = summaries_dir / "test-doc"
            ch_path.mkdir(exist_ok=True)
            (ch_path / f"{ch_name}.md").write_text(f"Content of chapter {i}", encoding="utf-8")
            chapters[ch_name] = ch_file

        # Create summary JSON
        summary = {
            "doc_id": "test-doc",
            "doc_name": "Test Document",
            "chapters": chapters,
        }
        (summaries_dir / "test-doc.json").write_text(
            json.dumps(summary, ensure_ascii=False), encoding="utf-8"
        )

        settings = Settings(
            chroma_persist_dir=str(tmp_path / "chroma"),
            architect_max_chapters_per_doc=max_chaps,
        )
        # Monkey-patch summaries_dir inside the closure
        with patch.object(Path, "parent", new_callable=lambda: property(lambda self: tmp_path)):
            # Rebuild — closure reads summaries_dir from settings.chroma_persist_dir
            pass

        # Simpler approach: create tools with patched settings path
        settings_patched = Settings(
            chroma_persist_dir=str(summaries_dir.parent / "chroma"),
            architect_max_chapters_per_doc=max_chaps,
        )
        tools = create_architect_tools(settings_patched)
        chap_tool = [t for t in tools if t.name == "get_chapter_text"][0]

        # Read max_chaps chapters — should succeed
        for i in range(max_chaps):
            result = chap_tool.invoke({"doc_id": "test-doc", "chapter_title": f"Chapter {i}"})
            assert "Content of chapter" in result, f"Chapter {i} read failed: {result}"

        # Next read should hit limit
        result = chap_tool.invoke({"doc_id": "test-doc", "chapter_title": "Chapter 3"})
        assert "Limit reached" in result
        assert "search_documents" in result


# ────────────────────────────────────────────────────────────────────
# 5. TestArchitectRecursionLimit
# ────────────────────────────────────────────────────────────────────

class TestArchitectRecursionLimit(unittest.TestCase):
    """run_architect passes recursion_limit in config dict."""

    @pytest.mark.asyncio
    @patch("scorm_agents.architect.agent.create_architect_tools")
    @patch("scorm_agents.architect.agent.create_llm")
    @patch("scorm_agents.architect.agent.create_react_agent")
    async def test_architect_run_passes_recursion_limit(
        self, mock_create_agent, mock_llm, mock_tools
    ):
        """ainvoke is called with config containing recursion_limit=30."""
        from scorm_agents.architect.agent import run_architect

        # Mock agent that returns valid JSON
        mock_agent = AsyncMock()
        mock_agent.ainvoke.return_value = {
            "messages": [
                MagicMock(
                    content='```json\n{"title": "Test", "description": "D", "modules": []}\n```',
                    type="ai",
                    tool_calls=[],
                )
            ]
        }
        mock_create_agent.return_value = mock_agent
        mock_tools.return_value = []

        settings = Settings()
        await run_architect(settings)

        # Check that ainvoke was called with recursion_limit
        call_args = mock_agent.ainvoke.call_args
        config = call_args[1].get("config") or call_args[0][1] if len(call_args[0]) > 1 else call_args[1].get("config", {})
        # The config is passed as keyword arg
        actual_config = call_args.kwargs.get("config", {})
        assert actual_config.get("recursion_limit") == 30, f"Config was: {actual_config}"


# ────────────────────────────────────────────────────────────────────
# 6. TestWriterToolsCreation
# ────────────────────────────────────────────────────────────────────

class TestWriterToolsCreation(unittest.TestCase):
    """create_writer_tools returns 3 tools with correct names."""

    @patch("scorm_agents.writer.tools.create_embeddings")
    @patch("scorm_agents.writer.tools.VectorStore")
    def test_writer_tools_creation(self, mock_store, mock_emb):
        """3 tools: search_chunks, get_chapter_text, list_available_chapters."""
        from scorm_agents.writer.tools import create_writer_tools

        tools = create_writer_tools(Settings(), summaries_dir="/tmp/fake")
        names = [t.name for t in tools]
        assert len(tools) == 3
        assert "search_chunks" in names
        assert "get_chapter_text" in names
        assert "list_available_chapters" in names


# ────────────────────────────────────────────────────────────────────
# 7. TestWriterChapterDedup
# ────────────────────────────────────────────────────────────────────

class TestWriterChapterDedup(unittest.TestCase):
    """search_chunks deduplicates against fetched chapter text."""

    @patch("scorm_agents.writer.tools.create_embeddings")
    @patch("scorm_agents.writer.tools.VectorStore")
    def test_writer_chapter_dedup_in_search(self, mock_store_cls, mock_emb_cls):
        """Chunks overlapping with fetched chapter text are filtered out."""
        from scorm_agents.writer.tools import create_writer_tools

        import tempfile
        tmp = Path(tempfile.mkdtemp())
        summaries_dir = tmp / "summaries"
        summaries_dir.mkdir(parents=True)

        # Create fake chapter
        chapter_text = "This is the full chapter text about neural networks."
        ch_dir = summaries_dir / "doc1"
        ch_dir.mkdir()
        (ch_dir / "Chapter 1.md").write_text(chapter_text, encoding="utf-8")
        summary = {
            "doc_id": "doc1",
            "doc_name": "Doc 1",
            "chapters": {"Chapter 1": "doc1/Chapter 1.md"},
        }
        (summaries_dir / "doc1.json").write_text(json.dumps(summary), encoding="utf-8")

        settings = Settings(
            chroma_persist_dir=str(tmp / "chroma"),
            writer_max_chapters_per_doc=3,
            retrieval_similarity_threshold=0.99,  # Allow all for this test
        )

        # Mock store and embeddings
        mock_store = MagicMock()
        mock_store_cls.return_value = mock_store

        mock_emb = AsyncMock()
        mock_emb.aembed_query = AsyncMock(return_value=[0.1] * 10)
        mock_emb_cls.return_value = mock_emb

        tools = create_writer_tools(settings, summaries_dir=summaries_dir)
        chap_tool = [t for t in tools if t.name == "get_chapter_text"][0]
        search_tool = [t for t in tools if t.name == "search_chunks"][0]

        # First, read a chapter (populates fetched_chapter_texts)
        result = chap_tool.invoke({"doc_id": "doc1", "chapter_title": "Chapter 1"})
        assert "neural networks" in result

        # Now mock search to return a chunk that overlaps with chapter text
        mock_store.query.return_value = {
            "documents": [["This is the full chapter text about neural networks.", "Unique content not in chapter"]],
            "metadatas": [[{"headings": "[]"}, {"headings": "[]"}]],
            "distances": [[0.1, 0.2]],
        }

        # search_chunks should filter out the overlapping chunk
        loop = asyncio.get_event_loop()
        search_result = loop.run_until_complete(
            search_tool.ainvoke({"query": "neural networks"})
        )
        # Overlapping chunk should be filtered, unique one should remain
        assert "Unique content not in chapter" in search_result
        assert "This is the full chapter text about neural networks" not in search_result


# ────────────────────────────────────────────────────────────────────
# 8. TestWriterChapterLimit
# ────────────────────────────────────────────────────────────────────

class TestWriterChapterLimit(unittest.TestCase):
    """Writer get_chapter_text enforces per-doc limit."""

    @patch("scorm_agents.writer.tools.create_embeddings")
    @patch("scorm_agents.writer.tools.VectorStore")
    def test_writer_chapter_read_limit(self, mock_store, mock_emb):
        """After writer_max_chapters_per_doc reads, returns limit message."""
        from scorm_agents.writer.tools import create_writer_tools

        import tempfile
        tmp = Path(tempfile.mkdtemp())
        summaries_dir = tmp / "summaries"
        summaries_dir.mkdir(parents=True)

        max_chaps = 2
        chapters = {}
        ch_dir = summaries_dir / "doc1"
        ch_dir.mkdir()
        for i in range(4):
            ch_name = f"Ch {i}"
            (ch_dir / f"{ch_name}.md").write_text(f"Content {i}", encoding="utf-8")
            chapters[ch_name] = f"doc1/{ch_name}.md"

        summary = {
            "doc_id": "doc1",
            "doc_name": "Doc 1",
            "chapters": chapters,
        }
        (summaries_dir / "doc1.json").write_text(json.dumps(summary), encoding="utf-8")

        settings = Settings(
            chroma_persist_dir=str(tmp / "chroma"),
            writer_max_chapters_per_doc=max_chaps,
        )
        tools = create_writer_tools(settings, summaries_dir=summaries_dir)
        chap_tool = [t for t in tools if t.name == "get_chapter_text"][0]

        # Read max_chaps chapters — should succeed
        for i in range(max_chaps):
            result = chap_tool.invoke({"doc_id": "doc1", "chapter_title": f"Ch {i}"})
            assert f"Content {i}" in result

        # Next read should hit limit
        result = chap_tool.invoke({"doc_id": "doc1", "chapter_title": "Ch 2"})
        assert "Limit reached" in result
        assert "search_chunks" in result


# ────────────────────────────────────────────────────────────────────
# 9. TestWriteLessonReAct
# ────────────────────────────────────────────────────────────────────

class TestWriteLessonReAct(unittest.TestCase):
    """write_lesson uses create_react_agent."""

    @pytest.mark.asyncio
    @patch("scorm_agents.writer.agent.create_writer_tools")
    @patch("scorm_agents.writer.agent.create_llm")
    @patch("scorm_agents.writer.agent.create_react_agent")
    async def test_write_lesson_uses_react_agent(
        self, mock_create_agent, mock_llm, mock_tools
    ):
        """write_lesson returns LessonContent using ReAct agent."""
        from scorm_agents.writer.agent import write_lesson
        from scorm_agents.writer.schema import LessonContent

        # Mock agent that returns lesson content
        mock_agent = AsyncMock()
        final_msg = MagicMock()
        final_msg.content = "# Test Lesson\n\nGreat content here."
        final_msg.type = "ai"
        final_msg.tool_calls = []
        mock_agent.ainvoke.return_value = {"messages": [final_msg]}
        mock_create_agent.return_value = mock_agent
        mock_tools.return_value = []

        settings = Settings()
        result = await write_lesson(
            settings=settings,
            lesson_title="Test Lesson",
            objectives=["Obj 1"],
            module_title="Module 1",
            course_title="Course 1",
        )

        assert isinstance(result, LessonContent)
        assert result.title == "Test Lesson"
        assert "Great content here" in result.content
        mock_create_agent.assert_called_once()
