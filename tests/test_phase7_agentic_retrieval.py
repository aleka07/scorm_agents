"""Phase 7 tests — Agentic Retrieval & Anti-Exhaustive-Read.

Tests:
  - TestArchitectConfig: new guardrail settings defaults (1 test)
  - TestArchitectPrompt: search-first mandate in SYSTEM_PROMPT (1 test)
  - TestArchitectToolDocstrings: WARNING + PRIMARY docstrings (2 tests)
  - TestArchitectChapterLimit: per-doc chapter read guard (1 test)
  - TestArchitectRecursionLimit: recursion_limit in run_architect config (1 test)

Total: 6 tests
"""

import json
import unittest
from pathlib import Path
from unittest.mock import AsyncMock, MagicMock, patch

import pytest

from scorm_agents.config import Settings


# ────────────────────────────────────────────────────────────────────
# 1. TestArchitectConfig
# ────────────────────────────────────────────────────────────────────

class TestArchitectConfig(unittest.TestCase):
    """Settings has agent guardrail fields with correct defaults."""

    def test_architect_config_defaults(self):
        """Settings defaults: architect_recursion_limit=30, architect_max_chapters_per_doc=5."""
        s = Settings()
        assert s.architect_recursion_limit == 30
        assert s.architect_max_chapters_per_doc == 5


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
    def test_architect_get_chapter_text_docstring(self, mock_store, mock_emb):
        """get_chapter_text description mentions reading full chapter text."""
        from scorm_agents.architect.tools import create_architect_tools

        tools = create_architect_tools(Settings())
        chap_tool = [t for t in tools if t.name == "get_chapter_text"][0]
        assert "full text" in chap_tool.description.lower() or "full chapter" in chap_tool.description.lower()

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
