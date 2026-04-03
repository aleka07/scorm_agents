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


class QuestionBankState(TypedDict):
    """State for Question Bank operations within the pipeline."""

    db_path: str
    lesson_id: str
    question_ids: list[str]
    mcq_count: int
    true_false_count: int
    matching_count: int
    generation_pass: int
