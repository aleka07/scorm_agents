"""Phase 6 tests — Chapter Splitting Fix + Writer Pipeline Improvements.

Tests:
  - TestChaptersFromChunks: _chapters_from_chunks groups by heading (3 tests)
  - TestArchitectSearchInstruct: search_documents uses embed_queries (1 test)
  - TestDeterministicQueries: _generate_queries from title+objectives (2 tests)
  - TestQueryAttribution: write_lesson includes "retrieved by:" (1 test)
  - TestWriterPipelineUpdated: exactly 1 LLM call per lesson (1 test)
  - TestQualityGateFallback: threshold fallback when all chunks filtered (1 test)
  - TestSmallDocBypass: skip retrieval for small docs (2 tests)

Total: 11 tests
"""

import unittest
from unittest.mock import AsyncMock, MagicMock, patch

import pytest

from scorm_agents.config import Settings


# ────────────────────────────────────────────────────────────────────
# 1. TestChaptersFromChunks
# ────────────────────────────────────────────────────────────────────

class TestChaptersFromChunks(unittest.TestCase):
    """_chapters_from_chunks groups chunks by headings[0] (BUG-2 fix)."""

    def _make_chunk(self, text: str, headings: list[str]):
        from scorm_agents.ingestion.chunker import DocumentChunk
        return DocumentChunk(
            text=text,
            headings=headings,
            doc_id="test",
            doc_name="test.pdf",
            chunk_index=0,
        )

    def test_chapters_from_chunks_groups_by_heading(self):
        """Chunks with headings → chapters with real heading titles (not "Part N")."""
        from scorm_agents.ingestion.pipeline import _chapters_from_chunks

        chunks = [
            self._make_chunk("Intro text", ["Introduction"]),
            self._make_chunk("More intro", ["Introduction"]),
            self._make_chunk("Method text", ["Methods"]),
            self._make_chunk("Results text", ["Results"]),
        ]

        chapters = _chapters_from_chunks(chunks)
        titles = [c.title for c in chapters]

        assert titles == ["Introduction", "Methods", "Results"]
        assert "Part" not in titles[0]
        assert "Intro text" in chapters[0].content
        assert "More intro" in chapters[0].content

    def test_chapters_from_chunks_no_headings_fallback(self):
        """Chunks without headings → falls back to split_markdown_by_chapters."""
        from scorm_agents.ingestion.pipeline import _chapters_from_chunks

        chunks = [
            self._make_chunk("Some text without headings", []),
            self._make_chunk("More text", []),
        ]

        # Should not raise — falls back gracefully
        chapters = _chapters_from_chunks(chunks)
        assert len(chapters) >= 1  # at least one chapter from fallback

    def test_chapters_from_chunks_preserves_order(self):
        """Multiple headings → chapters maintain document order (OrderedDict)."""
        from scorm_agents.ingestion.pipeline import _chapters_from_chunks

        chunks = [
            self._make_chunk("A text", ["Alpha"]),
            self._make_chunk("B text", ["Beta"]),
            self._make_chunk("G text", ["Gamma"]),
            self._make_chunk("More A", ["Alpha"]),
        ]

        chapters = _chapters_from_chunks(chunks)
        titles = [c.title for c in chapters]

        assert titles == ["Alpha", "Beta", "Gamma"]
        # Alpha should have both texts
        assert "A text" in chapters[0].content
        assert "More A" in chapters[0].content


# ────────────────────────────────────────────────────────────────────
# 2. TestArchitectSearchInstruct
# ────────────────────────────────────────────────────────────────────

class TestArchitectSearchInstruct(unittest.TestCase):
    """search_documents uses embed_queries with Instruct-prefix (6.4)."""

    @pytest.mark.asyncio
    @patch("scorm_agents.architect.tools.embed_queries")
    @patch("scorm_agents.architect.tools.VectorStore")
    @patch("scorm_agents.architect.tools.create_embeddings")
    async def test_search_documents_uses_embed_queries(
        self, mock_create_emb, mock_store_cls, mock_embed_queries
    ):
        """search_documents calls embed_queries() (not aembed_query())."""
        from scorm_agents.architect.tools import create_architect_tools

        mock_emb = MagicMock()
        mock_create_emb.return_value = mock_emb

        mock_store = MagicMock()
        mock_store.query.return_value = {
            "documents": [["chunk text"]],
            "metadatas": [[{"doc_name": "test.pdf", "headings": "[]"}]],
        }
        mock_store_cls.return_value = mock_store

        mock_embed_queries.return_value = [[0.1] * 10]

        settings = Settings()
        tools = create_architect_tools(settings)
        search_tool = [t for t in tools if t.name == "search_documents"][0]
        await search_tool.ainvoke({"query": "test query"})

        mock_embed_queries.assert_called_once_with(mock_emb, ["test query"])


# ────────────────────────────────────────────────────────────────────
# 3. TestDeterministicQueries
# ────────────────────────────────────────────────────────────────────

class TestDeterministicQueries(unittest.TestCase):
    """_generate_queries builds queries from title + objectives (ADR-058)."""

    def test_deterministic_queries_from_objectives(self):
        """title + objectives → [title, obj1, obj2]."""
        from scorm_agents.writer.agent import _generate_queries

        result = _generate_queries("Lesson Title", ["obj1", "obj2"], "Mod", "Course")
        assert result == ["Lesson Title", "obj1", "obj2"]

    def test_deterministic_queries_with_headings(self):
        """With relevant_headings → includes "title heading" combos."""
        from scorm_agents.writer.agent import _generate_queries

        result = _generate_queries(
            "Lesson Title", ["obj1"], "Mod", "Course",
            relevant_headings=["Chapter 1"],
        )
        assert "Lesson Title" in result
        assert "obj1" in result
        assert "Lesson Title Chapter 1" in result


# ────────────────────────────────────────────────────────────────────
# 4. TestQueryAttribution
# ────────────────────────────────────────────────────────────────────

class TestQueryAttribution(unittest.TestCase):
    """write_lesson includes query attribution in generation prompt."""

    @pytest.mark.asyncio
    @patch("scorm_agents.writer.agent.VectorStore")
    @patch("scorm_agents.writer.agent._retrieve_and_rerank")
    @patch("scorm_agents.writer.agent.create_llm")
    async def test_write_lesson_includes_query_attribution(
        self, mock_llm_fn, mock_retrieve, mock_store_cls
    ):
        """Generation prompt contains 'retrieved by:' for each source."""
        from scorm_agents.writer.agent import write_lesson

        # Small doc bypass: return empty so it falls through
        mock_store = MagicMock()
        mock_store.get_all_chunks.return_value = []
        mock_store_cls.return_value = mock_store

        # _retrieve_and_rerank now returns list[tuple[str, str]]
        mock_retrieve.return_value = [
            ("Chunk text about topic", "Lesson Title"),
            ("Another chunk", "obj1"),
        ]

        mock_llm = AsyncMock()
        mock_llm.ainvoke.return_value = MagicMock(content="# Lesson\n\nContent here")
        mock_llm_fn.return_value = mock_llm

        await write_lesson(
            settings=Settings(),
            lesson_title="Test",
            objectives=["Obj 1"],
            module_title="Mod 1",
            course_title="Course 1",
        )

        # Check the prompt passed to LLM contains query attribution
        call_args = mock_llm.ainvoke.call_args[0][0]
        assert 'retrieved by: "Lesson Title"' in call_args
        assert 'retrieved by: "obj1"' in call_args


# ────────────────────────────────────────────────────────────────────
# 5. TestWriterPipelineUpdated
# ────────────────────────────────────────────────────────────────────

class TestWriterPipelineUpdated(unittest.TestCase):
    """write_lesson makes exactly 1 LLM call (generation only, ADR-058)."""

    @pytest.mark.asyncio
    @patch("scorm_agents.writer.agent.VectorStore")
    @patch("scorm_agents.writer.agent._retrieve_and_rerank")
    @patch("scorm_agents.writer.agent.create_llm")
    async def test_write_lesson_no_llm_for_queries(
        self, mock_llm_fn, mock_retrieve, mock_store_cls
    ):
        """LLM called exactly ONCE (only generation, not queries)."""
        from scorm_agents.writer.agent import write_lesson

        # Small doc bypass: return empty so it falls through
        mock_store = MagicMock()
        mock_store.get_all_chunks.return_value = []
        mock_store_cls.return_value = mock_store

        mock_retrieve.return_value = [("Chunk text", "query1")]

        mock_llm = AsyncMock()
        mock_llm.ainvoke.return_value = MagicMock(content="# Lesson\n\nContent")
        mock_llm_fn.return_value = mock_llm

        await write_lesson(
            settings=Settings(),
            lesson_title="Test",
            objectives=["Obj 1"],
            module_title="Mod 1",
            course_title="Course 1",
        )

        # create_llm called once (for generation only)
        mock_llm_fn.assert_called_once()
        # LLM invoked exactly once (generation)
        mock_llm.ainvoke.assert_called_once()


# ────────────────────────────────────────────────────────────────────
# 6. TestQualityGateFallback
# ────────────────────────────────────────────────────────────────────

class TestQualityGateFallback(unittest.TestCase):
    """Quality gate fallback when threshold filters all chunks."""

    @pytest.mark.asyncio
    @patch("scorm_agents.writer.agent.VectorStore")
    @patch("scorm_agents.writer.agent.embed_queries")
    @patch("scorm_agents.writer.agent.create_embeddings")
    async def test_cosine_path_fallback_when_all_filtered(
        self, mock_create_emb, mock_embed_queries, mock_store_cls
    ):
        """If all chunks exceed threshold, fallback returns top-N without filter."""
        from scorm_agents.writer.agent import _retrieve_and_rerank

        mock_embed_queries.return_value = [[0.1] * 10]

        # Store returns chunks with high distance (above 0.45 threshold)
        mock_store = MagicMock()
        mock_store.query.return_value = {
            "documents": [["High distance chunk A", "High distance chunk B"]],
            "distances": [[0.8, 0.9]],  # both above 0.45
            "metadatas": [
                [
                    {"headings": "[]"},
                    {"headings": "[]"},
                ]
            ],
        }
        mock_store_cls.return_value = mock_store

        settings = Settings(
            reranker_enabled=False,
            retrieval_similarity_threshold=0.45,
            retrieval_top_n=5,
        )
        result = await _retrieve_and_rerank(
            settings, ["test query"], "Test Lesson", None
        )

        # Should NOT be empty — fallback should return chunks
        assert len(result) > 0
        assert "High distance chunk A" in result[0][0]


# ────────────────────────────────────────────────────────────────────
# 7. TestSmallDocBypass
# ────────────────────────────────────────────────────────────────────

class TestSmallDocBypass(unittest.TestCase):
    """Small doc bypass: skip retrieval and use all chunks."""

    @pytest.mark.asyncio
    @patch("scorm_agents.writer.agent.create_llm")
    @patch("scorm_agents.writer.agent.VectorStore")
    async def test_small_doc_bypass_returns_all_chunks(
        self, mock_store_cls, mock_llm_fn
    ):
        """For small docs, write_lesson skips retrieval and passes all chunks to LLM."""
        from scorm_agents.writer.agent import write_lesson

        # Store returns chunks marked as small
        mock_store = MagicMock()
        mock_store.get_all_chunks.return_value = [
            ("Chunk 1 about topic X", {"detected_as_small": True, "headings": "[]", "chunk_index": 0}),
            ("Chunk 2 about topic Y", {"detected_as_small": True, "headings": "[]", "chunk_index": 1}),
        ]
        mock_store_cls.return_value = mock_store

        mock_llm = AsyncMock()
        mock_llm.ainvoke.return_value = MagicMock(content="# Lesson\n\nGenerated content")
        mock_llm_fn.return_value = mock_llm

        result = await write_lesson(
            settings=Settings(small_doc_bypass_retrieval=True),
            lesson_title="Test",
            objectives=["Obj 1"],
            module_title="Mod 1",
            course_title="Course 1",
        )

        # Should have content (not "No relevant content found")
        assert "No relevant content found" not in result.content
        # LLM was called (generation happened)
        mock_llm.ainvoke.assert_called_once()
        # Prompt should contain both chunks
        prompt = mock_llm.ainvoke.call_args[0][0]
        assert "Chunk 1 about topic X" in prompt
        assert "Chunk 2 about topic Y" in prompt

    @pytest.mark.asyncio
    @patch("scorm_agents.writer.agent._retrieve_and_rerank")
    @patch("scorm_agents.writer.agent.VectorStore")
    @patch("scorm_agents.writer.agent.create_llm")
    async def test_small_doc_bypass_disabled(
        self, mock_llm_fn, mock_store_cls, mock_retrieve
    ):
        """When bypass disabled, normal retrieval path is used."""
        from scorm_agents.writer.agent import write_lesson

        mock_retrieve.return_value = [("Retrieved chunk", "query")]

        mock_llm = AsyncMock()
        mock_llm.ainvoke.return_value = MagicMock(content="# Lesson\n\nContent")
        mock_llm_fn.return_value = mock_llm

        await write_lesson(
            settings=Settings(small_doc_bypass_retrieval=False),
            lesson_title="Test",
            objectives=["Obj 1"],
            module_title="Mod 1",
            course_title="Course 1",
        )

        # _retrieve_and_rerank should have been called (not bypassed)
        mock_retrieve.assert_called_once()
