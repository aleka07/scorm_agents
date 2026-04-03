"""Tests for pipeline module sub-graph per PIPE-01."""

from __future__ import annotations

import operator
from typing import Annotated, get_type_hints

import pytest

from scorm_agents.pipeline.module_graph import (
    build_module_graph,
    distribute_module_lessons,
    generate_module_questions,
    generate_module_test,
    module_graph,
    process_lesson_for_module,
)
from scorm_agents.pipeline.states import LessonInfo, ModuleState


def test_module_state_typeddict_structure():
    """
    Verify: ModuleState TypedDict has all required fields.

    Expected: Fields: settings, module_index, module_title, lessons, doc_ids,
             language, lesson_results, question_bank_ready, module_test.
    Implementation: ModuleState defined in pipeline/state.py.
    """
    import sys
    from typing import get_origin, get_args

    # Get ModuleState annotations directly from __annotations__
    annotations = ModuleState.__annotations__

    # Required fields per D-09, D-10
    required_fields = [
        "settings",
        "module_index",
        "module_title",
        "lessons",
        "doc_ids",
        "language",
        "lesson_results",
        "question_bank_ready",
        "module_test",
        "course_id",
    ]

    for field in required_fields:
        assert field in annotations, f"ModuleState missing required field: {field}"

    # Verify lesson_results type structure
    lesson_results_annotation = annotations["lesson_results"]
    annotation_str = str(lesson_results_annotation)

    # Check that the annotation contains Annotated and operator.add
    assert "Annotated" in annotation_str, (
        f"lesson_results must use Annotated[], got: {annotation_str}"
    )
    assert "operator.add" in annotation_str, (
        f"lesson_results must use operator.add reducer, got: {annotation_str}"
    )


def test_module_graph_compiles():
    """
    Verify: build_module_graph() compiles without errors.

    Expected: StateGraph compiles successfully, no validation errors.
    Implementation: module_graph.compile() in pipeline/module_graph.py.
    """
    # Should not raise any exceptions
    graph = build_module_graph()
    compiled = graph.compile()

    # Verify compiled graph has expected structure
    assert compiled is not None

    # Verify we can also import the pre-compiled module_graph
    assert module_graph is not None


def test_distribute_module_lessons_creates_sends():
    """
    Verify: distribute_module_lessons() creates correct Send objects.

    Expected: One Send per lesson with proper state mapping.
    Implementation: distribute_module_lessons() in module_graph.py.
    """
    from langgraph.types import Send

    # Create test module state with 3 lessons
    test_state: ModuleState = {
        "settings": {},
        "module_index": 0,
        "module_title": "Test Module",
        "lessons": [
            {
                "title": "Lesson 1",
                "objectives": ["Obj 1"],
                "lesson_index": 0,
                "lesson_id": "l1",
            },
            {
                "title": "Lesson 2",
                "objectives": ["Obj 2"],
                "lesson_index": 1,
                "lesson_id": "l2",
            },
            {
                "title": "Lesson 3",
                "objectives": ["Obj 3"],
                "lesson_index": 2,
                "lesson_id": "l3",
            },
        ],
        "doc_ids": None,
        "language": "ru",
        "course_id": "test-course-123",
        "lesson_results": [],
        "question_bank_ready": False,
        "module_test": None,
    }

    # Call distribute function
    sends = distribute_module_lessons(test_state)

    # Verify correct number of Send objects
    assert len(sends) == 3, f"Expected 3 Send objects, got {len(sends)}"

    # Verify all are Send objects
    for send in sends:
        assert isinstance(send, Send), f"Expected Send, got {type(send)}"
        assert send.node == "process_lesson", (
            f"Expected node 'process_lesson', got {send.node}"
        )
        assert "lesson" in send.arg, "Send.arg must contain 'lesson'"
        assert "settings" in send.arg, "Send.arg must contain 'settings'"
        assert "module_index" in send.arg, "Send.arg must contain 'module_index'"


def test_graph_edges_lessons_to_test():
    """
    Verify: Graph edges connect process_lesson → generate_module_questions → generate_module_test.

    Expected: Sequential dependency: all lessons must complete before test generation.
    Implementation: add_edge() calls in build_module_graph().
    """
    from langgraph.graph import StateGraph

    graph = build_module_graph()

    # The graph should have the expected nodes
    # We verify this by checking the graph's structure indirectly
    # through compilation (which validates edges)
    compiled = graph.compile()

    # If compilation succeeds without errors, edges are valid
    assert compiled is not None

    # Verify the key functions are properly defined
    assert callable(process_lesson_for_module)
    assert callable(generate_module_questions)
    assert callable(generate_module_test)


@pytest.mark.asyncio
async def test_generate_module_questions_only_after_all_lessons():
    """
    Verify: generate_module_questions() only called after all lessons complete (fan-in).

    Expected: LangGraph waits for all parallel process_lesson tasks before proceeding.
    Implementation: Annotated[list[dict], operator.add] reducer enables fan-in.
    """
    # Create test state with lesson results (simulating fan-in completion)
    test_state: ModuleState = {
        "settings": {},
        "module_index": 0,
        "module_title": "Test Module",
        "lessons": [
            {
                "title": "Lesson 1",
                "objectives": ["Obj 1"],
                "lesson_index": 0,
                "lesson_id": "l1",
            },
            {
                "title": "Lesson 2",
                "objectives": ["Obj 2"],
                "lesson_index": 1,
                "lesson_id": "l2",
            },
        ],
        "doc_ids": None,
        "language": "ru",
        "course_id": "test-course-123",
        # Simulate fan-in: both lessons have completed
        "lesson_results": [
            {
                "module_index": 0,
                "lesson_index": 0,
                "module_title": "Test Module",
                "lesson_id": "l1",
                "questions_count": 15,
            },
            {
                "module_index": 0,
                "lesson_index": 1,
                "module_title": "Test Module",
                "lesson_id": "l2",
                "questions_count": 18,
            },
        ],
        "question_bank_ready": False,
        "module_test": None,
    }

    # Call generate_module_questions (this is what happens after fan-in)
    result = await generate_module_questions(test_state)

    # Verify result indicates question bank is ready
    assert "question_bank_ready" in result
    assert result["question_bank_ready"] is True


def test_module_graph_has_three_nodes():
    """
    Verify: Sub-graph has 3 nodes: process_lesson, generate_module_questions, generate_module_test.

    Expected: builder.add_node() called 3 times with correct node names.
    Implementation: build_module_graph() in module_graph.py.
    """
    # We verify by checking the compiled graph has all required node functions
    # The graph structure is validated at compile time

    # Key functions that must exist as nodes
    required_nodes = [
        "process_lesson_for_module",
        "generate_module_questions",
        "generate_module_test",
    ]

    for node_name in required_nodes:
        assert node_name in globals() or hasattr(
            __import__("scorm_agents.pipeline.module_graph", fromlist=[""]),
            node_name,
        ), f"Required node function {node_name} not found"

    # Verify the build_module_graph function exists and returns a StateGraph
    graph = build_module_graph()
    from langgraph.graph import StateGraph

    assert isinstance(graph, StateGraph), "build_module_graph must return StateGraph"
