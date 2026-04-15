"""Extended pipeline state definitions with question generation tracking.

This module extends the base pipeline states from pipeline.py to include
tracking for 3-pass question generation and Question Bank integration.
"""

from __future__ import annotations

import operator
from typing import Annotated, Any, TypedDict

from scorm_agents.writer.schema import CourseContent


class PipelineState(TypedDict):
    """Extended pipeline state with question generation tracking."""

    settings: Any  # Settings (avoid circular import)
    course_structure: Any  # CourseStructure
    doc_ids: list[str] | None
    callbacks: list | None
    lesson_results: Annotated[list[dict], operator.add]
    course_content: CourseContent | None
    course_assessment: Any | None  # CourseAssessment
    language: str
    # Question Bank tracking
    question_bank_ids: dict[str, list[str]]  # lesson_id -> list of question_ids
    generation_passes_complete: dict[str, int]  # lesson_id -> highest pass completed


class LessonState(TypedDict):
    """Extended per-lesson state with question generation metadata."""

    settings: Any
    lesson_title: str
    objectives: list[str]
    module_title: str
    module_index: int
    lesson_index: int
    course_title: str
    doc_ids: list[str] | None
    callbacks: list | None
    language: str
    # Question Bank identifiers
    lesson_id: str  # Unique identifier for this lesson
    module_id: str  # Module identifier
    course_id: str  # Course identifier
    # Generation tracking
    generation_pass: int  # Current pass number (1, 2, or 3)
    previous_questions_text: list[str]  # Context from previous passes


class LessonInfo(TypedDict):
    """Minimal lesson information for module subgraph distribution.

    Used by distribute_module_lessons to create Send objects for parallel processing.
    Contains only the fields needed for lesson processing without full state.
    """

    title: str
    objectives: list[str]
    lesson_index: int
    lesson_id: str


class ModuleState(TypedDict):
    """State for a single module's subgraph processing.

    Per D-09, D-10: Module as sub-graph pattern for sequential coordination.
    Parallel lessons run first (fan-out), then sequential nodes wait for completion.
    """

    settings: Any  # Settings for LLM and DB connections
    module_index: int  # Index in course structure
    module_title: str  # Module title for identification
    course_title: str  # Parent course title for RAG context
    lessons: list[LessonInfo]  # Lessons to process in parallel
    doc_ids: list[str] | None  # Document IDs for RAG context
    language: str  # Language code ('ru' or 'kk')
    course_id: str  # Parent course identifier
    # Fan-in results from parallel lesson processing
    lesson_results: Annotated[list[dict], operator.add]  # Fan-in reducer
    # Question bank state (sequential after lessons complete)
    question_bank_ready: bool  # True when all lesson questions stored
    # Module test result (placeholder for Phase 6)
    module_test: dict | None  # Generated module test questions


class QuestionBankState(TypedDict):
    """State for Question Bank operations within the pipeline."""

    db_path: str
    lesson_id: str
    question_ids: list[str]
    mcq_count: int
    true_false_count: int
    matching_count: int
    generation_pass: int
