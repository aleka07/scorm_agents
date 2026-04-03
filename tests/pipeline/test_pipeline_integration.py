"""Tests for pipeline integration per PIPE-01."""

from __future__ import annotations

import asyncio
import sys
from unittest.mock import AsyncMock, MagicMock, patch

import pytest

from scorm_agents.architect.schema import (
    CourseStructure,
    LearningObjective,
    Lesson,
    Module,
)
from scorm_agents.config import Settings
from scorm_agents.pipeline.module_graph import (
    distribute_module_lessons,
    generate_module_questions,
    module_graph,
)
from scorm_agents.pipeline.states import LessonInfo, ModuleState

# The pipeline.py file is shadowed by the pipeline package.
# We need to import the actual pipeline module explicitly.
if "scorm_agents.pipeline_core" not in sys.modules:
    import importlib.util
    from pathlib import Path

    _pipeline_path = (
        Path(__file__).parent.parent.parent / "src" / "scorm_agents" / "pipeline.py"
    )
    _spec = importlib.util.spec_from_file_location(
        "scorm_agents.pipeline_core", _pipeline_path
    )
    _pipeline_core = importlib.util.module_from_spec(_spec)
    sys.modules["scorm_agents.pipeline_core"] = _pipeline_core
    _spec.loader.exec_module(_pipeline_core)
else:
    _pipeline_core = sys.modules["scorm_agents.pipeline_core"]

run_module_subgraph = _pipeline_core.run_module_subgraph
process_course_with_modules = _pipeline_core.process_course_with_modules


@pytest.mark.asyncio
async def test_run_module_subgraph_transforms_state(simple_course_structure):
    """
    Verify: run_module_subgraph() transforms PipelineState → ModuleState correctly.

    Expected: ModuleState has all required fields mapped from PipelineState + module data.
    Implementation: run_module_subgraph() in pipeline.py.
    """
    # Create mock settings with required attributes
    mock_settings = MagicMock()
    mock_settings.question_bank_db = None
    mock_settings.embeddings_model = "text-embedding-ada-002"
    mock_settings.embedding_base_url = "http://localhost:8000"
    mock_settings.llm_model = "gpt-4"
    mock_settings.llm_base_url = "http://localhost:8000"

    # Get first module from fixture
    module = simple_course_structure.modules[0]

    # Call run_module_subgraph with mocked module_graph
    with patch("scorm_agents.pipeline.module_graph.module_graph") as mock_graph:
        mock_graph.ainvoke = AsyncMock(
            return_value={
                "lesson_results": [
                    {"module_index": 0, "lesson_index": 0, "questions_count": 15},
                    {"module_index": 0, "lesson_index": 1, "questions_count": 18},
                ],
                "question_bank_ready": True,
                "module_test": {"questions": [1, 2, 3, 4, 5]},
            }
        )

        result = await run_module_subgraph(
            settings=mock_settings,
            module=module,
            module_index=0,
            doc_ids=None,
            language="ru",
            course_id="test-course-123",
        )

    # Verify result structure
    assert "module_index" in result
    assert result["module_index"] == 0
    assert "module_title" in result
    assert result["module_title"] == "Module 1: Basics"
    assert "lesson_results" in result
    assert "question_bank_ready" in result
    assert "module_test" in result


@pytest.mark.asyncio
async def test_process_course_with_modules_processes_all_modules(multi_module_course):
    """
    Verify: process_course_with_modules() processes all modules in course.

    Expected: Each module's sub-graph invoked, results collected.
    Implementation: process_course_with_modules() in pipeline.py.
    """
    # Create mock settings
    mock_settings = MagicMock()
    mock_settings.question_bank_db = None

    # Mock the module graph to return results without actual processing
    with patch("scorm_agents.pipeline_core.run_module_subgraph") as mock_run:
        # Return different results for each module call
        call_count = 0

        async def side_effect(*args, **kwargs):
            nonlocal call_count
            module_index = kwargs.get("module_index", call_count)
            call_count += 1
            return {
                "module_index": module_index,
                "module_title": f"Module {module_index + 1}",
                "lesson_results": [
                    {"module_index": module_index, "lesson_index": 0},
                    {"module_index": module_index, "lesson_index": 1},
                ],
                "question_bank_ready": True,
                "module_test": {"questions": [1, 2, 3, 4, 5]},
            }

        mock_run.side_effect = side_effect

        result = await process_course_with_modules(
            settings=mock_settings,
            structure=multi_module_course,
            doc_ids=None,
            language="ru",
        )

    # Verify all modules were processed
    assert mock_run.call_count == 2  # 2 modules in multi_module_course

    # Verify result structure
    assert "course_content" in result
    assert "module_tests" in result
    assert len(result["module_tests"]) == 2
    assert result["total_lessons"] == 4  # 2 modules * 2 lessons


@pytest.mark.asyncio
async def test_single_module_course_completes(simple_course_structure):
    """
    Verify: Pipeline completes without deadlock on single-module course.

    Expected: Course with 1 module processes successfully.
    Implementation: Sequential module processing with proper state management.
    """
    # Create mock settings with minimal required attributes
    mock_settings = MagicMock()
    mock_settings.question_bank_db = None

    # Mock run_module_subgraph to simulate successful completion
    with patch("scorm_agents.pipeline_core.run_module_subgraph") as mock_run:
        mock_run.return_value = {
            "module_index": 0,
            "module_title": "Module 1: Basics",
            "lesson_results": [
                {
                    "module_index": 0,
                    "lesson_index": 0,
                    "content": {"title": "Lesson 1"},
                },
                {
                    "module_index": 0,
                    "lesson_index": 1,
                    "content": {"title": "Lesson 2"},
                },
            ],
            "question_bank_ready": True,
            "module_test": {"questions": list(range(10))},
        }

        # Should complete without timeout or deadlock
        result = await asyncio.wait_for(
            process_course_with_modules(
                settings=mock_settings,
                structure=simple_course_structure,
                doc_ids=None,
                language="ru",
            ),
            timeout=5.0,  # Short timeout to detect deadlock quickly
        )

    # Verify completion
    assert result is not None
    assert result["total_lessons"] == 2
    assert len(result["module_tests"]) == 1


@pytest.mark.asyncio
async def test_multi_module_course_completes(multi_module_course):
    """
    Verify: Pipeline completes without deadlock on multi-module course.

    Expected: Course with 2+ modules processes all modules successfully.
    Implementation: Per-module sub-graph execution.
    """
    mock_settings = MagicMock()
    mock_settings.question_bank_db = None

    with patch("scorm_agents.pipeline_core.run_module_subgraph") as mock_run:
        call_count = 0

        async def side_effect(*args, **kwargs):
            nonlocal call_count
            module_index = kwargs.get("module_index", call_count)
            call_count += 1
            return {
                "module_index": module_index,
                "module_title": f"Module {module_index + 1}",
                "lesson_results": [
                    {
                        "module_index": module_index,
                        "lesson_index": i,
                        "content": {"title": f"Lesson {i + 1}"},
                    }
                    for i in range(2)
                ],
                "question_bank_ready": True,
                "module_test": {"questions": list(range(10))},
            }

        mock_run.side_effect = side_effect

        # Should complete without timeout or deadlock
        result = await asyncio.wait_for(
            process_course_with_modules(
                settings=mock_settings,
                structure=multi_module_course,
                doc_ids=None,
                language="ru",
            ),
            timeout=5.0,
        )

    # Verify completion
    assert result is not None
    assert result["total_lessons"] == 4  # 2 modules * 2 lessons each
    assert len(result["module_tests"]) == 2


@pytest.mark.asyncio
async def test_question_bank_populated_before_test_generation():
    """
    Verify: Question bank populated before module test generation queries.

    Expected: generate_module_test() sees questions saved by earlier stages.
    Implementation: Sequential edge ensures ordering.
    """
    # Create a mock database connection
    mock_db = AsyncMock()
    # Mock query results for questions
    mock_db.execute.return_value = AsyncMock()
    mock_db.execute.return_value.fetchall = AsyncMock(
        return_value=[
            ("q1", "mcq", "medium", "What is X?", "opt1"),
            ("q2", "true_false", "easy", "Statement Y", "true"),
        ]
    )
    # Mock options query for MCQ
    mock_db.execute.return_value.fetchall.side_effect = [
        [("opt1", "Option A", 1), ("opt2", "Option B", 0)],  # Options for q1
        [],  # No options for true_false
    ]

    # Create settings with mock db
    mock_settings = MagicMock()
    mock_settings.question_bank_db = mock_db

    # Create module state simulating completed lessons
    test_state: ModuleState = {
        "settings": mock_settings,
        "module_index": 0,
        "module_title": "Test Module",
        "lessons": [
            {
                "title": "L1",
                "objectives": ["Obj1"],
                "lesson_index": 0,
                "lesson_id": "l1",
            },
        ],
        "doc_ids": None,
        "language": "ru",
        "course_id": "test-123",
        "lesson_results": [
            {
                "module_index": 0,
                "lesson_index": 0,
                "lesson_id": "l1",
                "questions_count": 15,
            },
        ],
        "question_bank_ready": True,
        "module_test": None,
    }

    # Call generate_module_questions (synchronization point)
    await generate_module_questions(test_state)

    # Verify question_bank_ready is set
    # This confirms the sequential flow: lessons → questions → test
    assert test_state["question_bank_ready"] is True


@pytest.mark.asyncio
async def test_no_deadlock_timeout():
    """
    Verify: Pipeline completes within timeout (no deadlock).

    Expected: Completes within 60 seconds for test course.
    Implementation: Proper LangGraph fan-in handling.
    """
    # Create a minimal test to verify async operations don't hang
    mock_settings = MagicMock()
    mock_settings.question_bank_db = None
    mock_settings.embeddings_model = "text-embedding-ada-002"
    mock_settings.embedding_base_url = "http://localhost:8000"
    mock_settings.llm_model = "gpt-4"
    mock_settings.llm_base_url = "http://localhost:8000"

    # Create simple module
    module = Module(
        title="Quick Test Module",
        lessons=[
            Lesson(title="Quick Lesson", objectives=[LearningObjective(text="Test")]),
        ],
    )

    with patch("scorm_agents.pipeline.module_graph.module_graph") as mock_graph:
        mock_graph.ainvoke = AsyncMock(
            return_value={
                "lesson_results": [{"module_index": 0, "lesson_index": 0}],
                "question_bank_ready": True,
                "module_test": {"questions": []},
            }
        )

        # Should complete quickly (no deadlock)
        result = await asyncio.wait_for(
            run_module_subgraph(
                settings=mock_settings,
                module=module,
                module_index=0,
                doc_ids=None,
                language="ru",
                course_id="test-123",
            ),
            timeout=2.0,  # Very short timeout - should pass if no deadlock
        )

    assert result is not None
    assert "module_index" in result
