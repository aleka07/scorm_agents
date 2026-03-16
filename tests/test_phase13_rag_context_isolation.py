"""Phase 13 tests — RAG Context Isolation.

Tests:
  - TestAssessmentGrounding: source_chunks removed from prompt (3 tests)
  - TestHeadingContext: heading prefix in retrieved chunks (3 tests)
  - TestPerLessonDocIds: schema + pipeline routing (4 tests)
  - TestDoclingCacheClear: cache clear endpoint (2 tests)
"""

import json
import pytest
from unittest.mock import AsyncMock, MagicMock, patch

from scorm_agents.config import Settings


# ────────────────────────────────────────────────────────────────────
# 1. TestAssessmentGrounding
# ────────────────────────────────────────────────────────────────────

class TestAssessmentGrounding:
    """Assessment prompt uses lesson content only — no source_chunks (ADR-040)."""

    @pytest.mark.asyncio
    async def test_assessment_prompt_no_source_chunks(self):
        """Source chunks NOT included in the LLM prompt, even if populated."""
        from scorm_agents.writer.schema import LessonContent

        settings = Settings()
        lesson = LessonContent(
            title="Test Lesson",
            objectives=["Obj 1"],
            content="This is the lesson content about digital twins.",
            source_chunks=["SECRET_SOURCE_CHUNK_1", "SECRET_SOURCE_CHUNK_2"],
        )

        mock_llm = AsyncMock()
        mock_response = MagicMock()
        mock_response.content = json.dumps({
            "mcq": [{"question": "Q?", "options": [
                {"text": "A", "is_correct": True},
                {"text": "B", "is_correct": False},
                {"text": "C", "is_correct": False},
                {"text": "D", "is_correct": False},
            ], "explanation": "E"}],
            "true_false": [], "matching": [],
        })
        mock_llm.ainvoke.return_value = mock_response

        with patch("scorm_agents.assessment.agent.create_llm", return_value=mock_llm):
            from scorm_agents.assessment.agent import generate_lesson_assessment
            await generate_lesson_assessment(settings, lesson)

        # Capture the user prompt sent to LLM
        call_args = mock_llm.ainvoke.call_args[0][0]
        user_prompt = call_args[1]["content"]
        assert "SECRET_SOURCE_CHUNK_1" not in user_prompt
        assert "SECRET_SOURCE_CHUNK_2" not in user_prompt
        assert "Source Material" not in user_prompt

    @pytest.mark.asyncio
    async def test_assessment_prompt_uses_lesson_content(self):
        """Prompt DOES contain the lesson content text."""
        from scorm_agents.writer.schema import LessonContent

        settings = Settings()
        lesson = LessonContent(
            title="Test Lesson",
            objectives=["Obj 1"],
            content="UNIQUE_LESSON_TEXT_FOR_TESTING",
            source_chunks=["chunk1"],
        )

        mock_llm = AsyncMock()
        mock_response = MagicMock()
        mock_response.content = json.dumps({
            "mcq": [], "true_false": [], "matching": [],
        })
        mock_llm.ainvoke.return_value = mock_response

        with patch("scorm_agents.assessment.agent.create_llm", return_value=mock_llm):
            from scorm_agents.assessment.agent import generate_lesson_assessment
            await generate_lesson_assessment(settings, lesson)

        call_args = mock_llm.ainvoke.call_args[0][0]
        user_prompt = call_args[1]["content"]
        assert "UNIQUE_LESSON_TEXT_FOR_TESTING" in user_prompt

    @pytest.mark.asyncio
    async def test_assessment_system_prompt_no_source_material_reference(self):
        """System prompt says 'lesson content' not 'source material'."""
        from scorm_agents.writer.schema import LessonContent

        settings = Settings()
        lesson = LessonContent(
            title="Test", objectives=[], content="content", source_chunks=[],
        )

        mock_llm = AsyncMock()
        mock_response = MagicMock()
        mock_response.content = json.dumps({
            "mcq": [], "true_false": [], "matching": [],
        })
        mock_llm.ainvoke.return_value = mock_response

        with patch("scorm_agents.assessment.agent.create_llm", return_value=mock_llm):
            from scorm_agents.assessment.agent import generate_lesson_assessment
            await generate_lesson_assessment(settings, lesson)

        call_args = mock_llm.ainvoke.call_args[0][0]
        system_prompt = call_args[0]["content"]
        assert "lesson content" in system_prompt
        assert "source material" not in system_prompt


# ────────────────────────────────────────────────────────────────────
# 2. TestHeadingContext
# ────────────────────────────────────────────────────────────────────

class TestHeadingContext:
    """Heading context prefix in retrieved chunks (ADR-041)."""

    @pytest.mark.asyncio
    async def test_cosine_path_returns_heading_context(self):
        """Chunks with headings get [Контекст: ...] prefix."""
        settings = Settings(reranker_enabled=False, retrieval_top_n=5)

        headings_json = json.dumps(["Chapter 1", "Section 1.1"])
        mock_query_result = {
            "documents": [["chunk_text_with_headings"]],
            "distances": [[0.1]],
            "metadatas": [[{"headings": headings_json}]],
        }

        mock_store = MagicMock()
        mock_store.query.return_value = mock_query_result

        mock_embed = AsyncMock()
        mock_embed.aembed_documents.return_value = [[0.1, 0.2]]

        with patch("scorm_agents.writer.agent.VectorStore", return_value=mock_store), \
             patch("scorm_agents.writer.agent.create_embeddings", return_value=mock_embed):
            from scorm_agents.writer.agent import _retrieve_and_rerank
            result = await _retrieve_and_rerank(
                settings, queries=["q"], lesson_title="Test", doc_ids=None,
            )

        assert len(result) == 1
        assert result[0].startswith("[Контекст: Chapter 1 > Section 1.1]")
        assert "chunk_text_with_headings" in result[0]

    @pytest.mark.asyncio
    async def test_cosine_path_no_headings_no_prefix(self):
        """Chunks without headings have no [Контекст:] prefix."""
        settings = Settings(reranker_enabled=False, retrieval_top_n=5)

        mock_query_result = {
            "documents": [["plain_chunk"]],
            "distances": [[0.2]],
            "metadatas": [[{"headings": "[]"}]],
        }

        mock_store = MagicMock()
        mock_store.query.return_value = mock_query_result

        mock_embed = AsyncMock()
        mock_embed.aembed_documents.return_value = [[0.1]]

        with patch("scorm_agents.writer.agent.VectorStore", return_value=mock_store), \
             patch("scorm_agents.writer.agent.create_embeddings", return_value=mock_embed):
            from scorm_agents.writer.agent import _retrieve_and_rerank
            result = await _retrieve_and_rerank(
                settings, queries=["q"], lesson_title="Test", doc_ids=None,
            )

        assert result == ["plain_chunk"]
        assert "[Контекст:" not in result[0]

    @pytest.mark.asyncio
    async def test_write_lesson_includes_heading_context_in_prompt(self):
        """write_lesson passes heading-prefixed chunks to the LLM prompt."""
        settings = Settings(reranker_enabled=False, retrieval_top_n=5)

        headings_json = json.dumps(["Heading A", "Heading B"])
        mock_query_result = {
            "documents": [["chunk_content_here"]],
            "distances": [[0.1]],
            "metadatas": [[{"headings": headings_json}]],
        }

        mock_store = MagicMock()
        mock_store.query.return_value = mock_query_result

        mock_embed = AsyncMock()
        mock_embed.aembed_documents.return_value = [[0.1, 0.2]]

        # Mock query generation LLM call
        mock_query_llm_response = MagicMock()
        mock_query_llm_response.content = json.dumps(["search query"])

        # Mock content generation LLM call
        mock_content_response = MagicMock()
        mock_content_response.content = "# Generated Lesson\nContent here."

        mock_llm = AsyncMock()
        mock_llm.ainvoke.side_effect = [mock_query_llm_response, mock_content_response]

        with patch("scorm_agents.writer.agent.VectorStore", return_value=mock_store), \
             patch("scorm_agents.writer.agent.create_embeddings", return_value=mock_embed), \
             patch("scorm_agents.writer.agent.create_llm", return_value=mock_llm):
            from scorm_agents.writer.agent import write_lesson
            result = await write_lesson(
                settings, lesson_title="Test", objectives=["Obj"],
                module_title="Mod", course_title="Course", doc_ids=None,
            )

        # The second LLM call (content generation) should have heading context
        content_call = mock_llm.ainvoke.call_args_list[1]
        user_prompt = content_call[0][0][1]["content"]
        assert "[Контекст: Heading A > Heading B]" in user_prompt


# ────────────────────────────────────────────────────────────────────
# 3. TestPerLessonDocIds
# ────────────────────────────────────────────────────────────────────

class TestPerLessonDocIds:
    """Per-lesson doc_id routing (ADR-042)."""

    def test_lesson_schema_has_source_doc_ids_default(self):
        """Lesson(title='X') has source_doc_ids == []."""
        from scorm_agents.architect.schema import Lesson
        lesson = Lesson(title="X")
        assert lesson.source_doc_ids == []

    def test_lesson_from_dict_parses_source_doc_ids(self):
        """CourseStructure._from_dict parses source_doc_ids from lesson dict."""
        from scorm_agents.architect.schema import CourseStructure
        raw = {
            "title": "Course",
            "description": "Desc",
            "modules": [{
                "title": "Module 1",
                "lessons": [{
                    "title": "Lesson 1",
                    "objectives": [{"text": "Obj 1"}],
                    "source_doc_ids": ["doc1", "doc2"],
                }],
            }],
        }
        cs = CourseStructure._from_dict(raw)
        assert cs.modules[0].lessons[0].source_doc_ids == ["doc1", "doc2"]

    def test_distribute_lessons_uses_per_lesson_doc_ids(self):
        """Lesson with source_doc_ids=['doc-a'] gets that in Send payload."""
        from scorm_agents.architect.schema import (
            CourseStructure, Module, Lesson, LearningObjective,
        )
        from scorm_agents.pipeline import distribute_lessons

        structure = CourseStructure(
            title="Course",
            modules=[Module(title="M1", lessons=[
                Lesson(title="L1", source_doc_ids=["doc-a"]),
                Lesson(title="L2", source_doc_ids=[]),
            ])],
        )
        state = {
            "course_structure": structure,
            "settings": Settings(),
            "doc_ids": ["global-doc"],
            "callbacks": None,
        }

        sends = distribute_lessons(state)
        # L1 should have per-lesson doc_ids
        assert sends[0].arg["doc_ids"] == ["doc-a"]
        # L2 should fall back to global
        assert sends[1].arg["doc_ids"] == ["global-doc"]

    def test_distribute_lessons_fallback_to_global(self):
        """Lesson with empty source_doc_ids gets global doc_ids from state."""
        from scorm_agents.architect.schema import (
            CourseStructure, Module, Lesson,
        )
        from scorm_agents.pipeline import distribute_lessons

        structure = CourseStructure(
            title="Course",
            modules=[Module(title="M1", lessons=[
                Lesson(title="L1"),
            ])],
        )
        state = {
            "course_structure": structure,
            "settings": Settings(),
            "doc_ids": ["fallback-doc"],
            "callbacks": None,
        }

        sends = distribute_lessons(state)
        assert sends[0].arg["doc_ids"] == ["fallback-doc"]


# ────────────────────────────────────────────────────────────────────
# 4. TestDoclingCacheClear
# ────────────────────────────────────────────────────────────────────

class TestDoclingCacheClear:
    """Docling Serve cache clear (ADR-043)."""

    @pytest.mark.asyncio
    async def test_clear_converters_calls_endpoint(self):
        """clear_converters() calls GET /v1/clear/converters."""
        from scorm_agents.ingestion.docling_client import DoclingServeClient

        mock_response = MagicMock()
        mock_response.raise_for_status = MagicMock()

        mock_http_client = AsyncMock()
        mock_http_client.get.return_value = mock_response

        client = DoclingServeClient("http://test:5001")
        client._client = mock_http_client

        await client.clear_converters()

        mock_http_client.get.assert_called_once_with("/v1/clear/converters")

    @pytest.mark.asyncio
    async def test_clear_converters_handles_failure(self):
        """clear_converters() swallows exceptions (non-critical)."""
        from scorm_agents.ingestion.docling_client import DoclingServeClient

        mock_http_client = AsyncMock()
        mock_http_client.get.side_effect = Exception("Connection refused")

        client = DoclingServeClient("http://test:5001")
        client._client = mock_http_client

        # Should NOT raise
        await client.clear_converters()
