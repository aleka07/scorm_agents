"""Phase 4 tests — Architect–Writer Integration.

Tests:
  - TestRelevantHeadingsSchema: default, parsing, backward compat (3 tests)
  - TestArchitectPrompt: relevant_headings in SYSTEM_PROMPT (1 test)
  - TestQueryAugmentation: heading hint injection + fallback (2 tests)
  - TestWriteCourseIntegration: heading pass-through + empty fallback (2 tests)

Total: 8 tests
"""

import pytest
from unittest.mock import AsyncMock, MagicMock, patch

from scorm_agents.architect.schema import (
    CourseStructure,
    Lesson,
    LearningObjective,
    Module,
)
from scorm_agents.architect.agent import SYSTEM_PROMPT
from scorm_agents.writer.agent import _generate_queries, write_lesson, write_course
from scorm_agents.config import Settings


# ────────────────────────────────────────────────────────────────────
# 1. TestRelevantHeadingsSchema
# ────────────────────────────────────────────────────────────────────

class TestRelevantHeadingsSchema:
    """Lesson schema relevant_headings field (ADR-047 / ADR-048)."""

    def test_lesson_has_relevant_headings_default(self):
        """Lesson(title='X').relevant_headings == []."""
        lesson = Lesson(title="X")
        assert lesson.relevant_headings == []

    def test_from_dict_parses_relevant_headings(self):
        """_from_dict with relevant_headings populated → field filled."""
        raw = {
            "title": "Test Course",
            "modules": [{
                "title": "Module 1",
                "lessons": [{
                    "title": "Lesson 1",
                    "relevant_headings": ["Chapter 3: Topic", "3.2 Subtopic"],
                }],
            }],
        }
        cs = CourseStructure._from_dict(raw)
        lesson = cs.modules[0].lessons[0]
        assert lesson.relevant_headings == ["Chapter 3: Topic", "3.2 Subtopic"]

    def test_from_dict_missing_relevant_headings(self):
        """_from_dict without relevant_headings → field is [] (backward compat)."""
        raw = {
            "title": "Test Course",
            "modules": [{
                "title": "Module 1",
                "lessons": [{
                    "title": "Lesson 1",
                }],
            }],
        }
        cs = CourseStructure._from_dict(raw)
        lesson = cs.modules[0].lessons[0]
        assert lesson.relevant_headings == []


# ────────────────────────────────────────────────────────────────────
# 2. TestArchitectPrompt
# ────────────────────────────────────────────────────────────────────

class TestArchitectPrompt:
    """Architect SYSTEM_PROMPT contains relevant_headings."""

    def test_system_prompt_includes_relevant_headings(self):
        """SYSTEM_PROMPT has relevant_headings in JSON example and explanation."""
        assert "relevant_headings" in SYSTEM_PROMPT
        # Verify both JSON example and explanatory text
        assert '"relevant_headings"' in SYSTEM_PROMPT
        assert "heading titles" in SYSTEM_PROMPT


# ────────────────────────────────────────────────────────────────────
# 3. TestQueryAugmentation
# ────────────────────────────────────────────────────────────────────

class TestQueryAugmentation:
    """Writer _generate_queries heading hint injection (ADR-047)."""

    @pytest.mark.asyncio
    async def test_generate_queries_with_headings_includes_hint(self):
        """When headings provided, prompt includes focus hint and heading text."""
        mock_response = MagicMock()
        mock_response.content = '["query 1", "query 2", "query 3"]'

        mock_llm = AsyncMock()
        mock_llm.ainvoke = AsyncMock(return_value=mock_response)

        with patch("scorm_agents.writer.agent.create_llm", return_value=mock_llm):
            settings = Settings()
            await _generate_queries(
                settings,
                lesson_title="Test Lesson",
                objectives=["Objective 1"],
                module_title="Module 1",
                course_title="Course 1",
                relevant_headings=["Chapter 3: Topic", "3.2 Subtopic"],
            )

        # Check the prompt sent to the LLM
        call_args = mock_llm.ainvoke.call_args
        prompt_text = call_args[0][0]
        assert "Focus your queries on content from these document sections" in prompt_text
        assert "Chapter 3: Topic" in prompt_text
        assert "3.2 Subtopic" in prompt_text

    @pytest.mark.asyncio
    async def test_generate_queries_without_headings_no_hint(self):
        """When headings absent, prompt does NOT contain focus hint."""
        mock_response = MagicMock()
        mock_response.content = '["query 1", "query 2", "query 3"]'

        mock_llm = AsyncMock()
        mock_llm.ainvoke = AsyncMock(return_value=mock_response)

        with patch("scorm_agents.writer.agent.create_llm", return_value=mock_llm):
            settings = Settings()
            await _generate_queries(
                settings,
                lesson_title="Test Lesson",
                objectives=["Objective 1"],
                module_title="Module 1",
                course_title="Course 1",
                relevant_headings=None,
            )

        call_args = mock_llm.ainvoke.call_args
        prompt_text = call_args[0][0]
        assert "Focus your queries" not in prompt_text


# ────────────────────────────────────────────────────────────────────
# 4. TestWriteCourseIntegration
# ────────────────────────────────────────────────────────────────────

class TestWriteCourseIntegration:
    """write_course threads relevant_headings to write_lesson."""

    @pytest.mark.asyncio
    async def test_write_course_passes_relevant_headings(self):
        """Lesson with relevant_headings=['H1'] → write_lesson gets relevant_headings=['H1']."""
        structure = CourseStructure(
            title="Test Course",
            modules=[
                Module(
                    title="Module 1",
                    lessons=[
                        Lesson(
                            title="Lesson 1",
                            objectives=[LearningObjective(text="Obj 1")],
                            relevant_headings=["H1", "H2"],
                        ),
                    ],
                ),
            ],
        )

        mock_lesson_content = MagicMock()
        with patch("scorm_agents.writer.agent.write_lesson", new_callable=AsyncMock, return_value=mock_lesson_content) as mock_wl:
            settings = Settings()
            await write_course(settings, structure)

            mock_wl.assert_called_once()
            call_kwargs = mock_wl.call_args[1]
            assert call_kwargs["relevant_headings"] == ["H1", "H2"]

    @pytest.mark.asyncio
    async def test_write_course_empty_headings_passes_none(self):
        """Lesson with relevant_headings=[] → write_lesson gets relevant_headings=None."""
        structure = CourseStructure(
            title="Test Course",
            modules=[
                Module(
                    title="Module 1",
                    lessons=[
                        Lesson(
                            title="Lesson 1",
                            objectives=[LearningObjective(text="Obj 1")],
                            relevant_headings=[],
                        ),
                    ],
                ),
            ],
        )

        mock_lesson_content = MagicMock()
        with patch("scorm_agents.writer.agent.write_lesson", new_callable=AsyncMock, return_value=mock_lesson_content) as mock_wl:
            settings = Settings()
            await write_course(settings, structure)

            mock_wl.assert_called_once()
            call_kwargs = mock_wl.call_args[1]
            assert call_kwargs["relevant_headings"] is None
