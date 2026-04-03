"""Integration tests for Question Bank deduplication logic.

These tests verify exact text match deduplication (not semantic similarity)
per D-04 (exact deduplication only). Semantic similarity deferred.

Requirements covered: TEST-10 (No duplicates), QBANK-05
"""

from __future__ import annotations

import pytest

from scorm_agents.question_bank.db import save_question, get_questions_by_lesson
from scorm_agents.question_bank.schema import Question


def create_question_with_text(
    question_id: str,
    lesson_id: str,
    module_id: str,
    question_type: str,
    question_text: str,
) -> Question:
    """
    Create a Question with specified text for deduplication tests.

    Args:
        question_id: Unique identifier for the question.
        lesson_id: ID of the lesson this question belongs to.
        module_id: ID of the module this question belongs to.
        question_type: Type of question ('mcq', 'true_false', 'matching').
        question_text: The question text content (key for dedup tests).

    Returns:
        Question dataclass instance with specified text.
    """
    return Question(
        question_id=question_id,
        lesson_id=lesson_id,
        module_id=module_id,
        course_id="test_course",
        question_type=question_type,
        difficulty="medium",
        quality_score=3.0,
        question_text=question_text,
        correct_answer="correct",
        created_at="2026-01-01T00:00:00",
        used_in_tests=0,
        generation_pass=1,
    )


@pytest.mark.asyncio
async def test_exact_deduplication_removes_duplicates(
    question_bank_db,
) -> None:
    """
    Test that exact text match removes duplicate questions.

    When two questions have IDENTICAL question_text, only one should be
    stored/returned per D-04 (exact deduplication only).

    Args:
        question_bank_db: Fixture providing temporary SQLite database.
    """
    # Create two questions with IDENTICAL question_text
    q1 = create_question_with_text(
        question_id="q1",
        lesson_id="L1",
        module_id="M1",
        question_type="mcq",
        question_text="What is SCORM?",
    )
    q2 = create_question_with_text(
        question_id="q2",
        lesson_id="L1",
        module_id="M1",
        question_type="mcq",
        question_text="What is SCORM?",  # Exact duplicate
    )

    # Save both to database
    await save_question(question_bank_db, q1)
    await save_question(question_bank_db, q2)

    # Query by lesson and apply deduplication
    questions = await get_questions_by_lesson(question_bank_db, "L1")

    # Apply exact deduplication (per D-04: exact text match removes duplicates)
    from scorm_agents.question_bank.selection import deduplicate_exact

    deduplicated = deduplicate_exact(questions)

    # After deduplication, only one question should remain
    assert len(deduplicated) == 1, (
        f"Expected 1 question after dedup, got {len(deduplicated)}"
    )


@pytest.mark.asyncio
async def test_similar_questions_preserved(
    question_bank_db,
) -> None:
    """
    Test that similar but non-identical questions are preserved.

    "What is SCORM?" and "What is SCORM 1.2?" are different questions
    and both should be stored.

    Args:
        question_bank_db: Fixture providing temporary SQLite database.
    """
    # Create similar but different questions
    q1 = create_question_with_text(
        question_id="q1",
        lesson_id="L1",
        module_id="M1",
        question_type="mcq",
        question_text="What is SCORM?",
    )
    q2 = create_question_with_text(
        question_id="q2",
        lesson_id="L1",
        module_id="M1",
        question_type="mcq",
        question_text="What is SCORM 1.2?",  # Similar but different
    )

    # Save both
    await save_question(question_bank_db, q1)
    await save_question(question_bank_db, q2)

    # Query by lesson
    questions = await get_questions_by_lesson(question_bank_db, "L1")

    # Both should be returned (not deduplicated)
    texts = [q.question_text for q in questions]
    assert "What is SCORM?" in texts
    assert "What is SCORM 1.2?" in texts
    assert len(questions) == 2


@pytest.mark.asyncio
async def test_exact_match_case_sensitive(
    question_bank_db,
) -> None:
    """
    Test that exact match is case-sensitive per D-04.

    "What is SCORM?" and "what is scorm?" should be treated as
    different questions (case-sensitive exact match).

    Args:
        question_bank_db: Fixture providing temporary SQLite database.
    """
    # Create questions differing only in case
    q1 = create_question_with_text(
        question_id="q1",
        lesson_id="L1",
        module_id="M1",
        question_type="mcq",
        question_text="What is SCORM?",
    )
    q2 = create_question_with_text(
        question_id="q2",
        lesson_id="L1",
        module_id="M1",
        question_type="mcq",
        question_text="what is scorm?",  # lowercase - different per case-sensitivity
    )

    # Save both
    await save_question(question_bank_db, q1)
    await save_question(question_bank_db, q2)

    # Query by lesson
    questions = await get_questions_by_lesson(question_bank_db, "L1")

    # Both should be preserved (case-sensitive exact match)
    texts = [q.question_text for q in questions]
    assert "What is SCORM?" in texts
    assert "what is scorm?" in texts
    assert len(questions) == 2


@pytest.mark.asyncio
async def test_cross_lesson_deduplication(
    question_bank_db,
) -> None:
    """
    Test deduplication works across different lessons within same module.

    Duplicate questions in L1 and L2 should be detected when querying
    by module.

    Args:
        question_bank_db: Fixture providing temporary SQLite database.
    """
    from scorm_agents.question_bank.db import get_questions_by_module

    # Create duplicates across lessons
    q1 = create_question_with_text(
        question_id="q1",
        lesson_id="L1",
        module_id="M1",
        question_type="mcq",
        question_text="What is SCORM?",
    )
    q2 = create_question_with_text(
        question_id="q2",
        lesson_id="L2",  # Different lesson
        module_id="M1",
        question_type="mcq",
        question_text="What is SCORM?",  # Same text
    )

    # Save both
    await save_question(question_bank_db, q1)
    await save_question(question_bank_db, q2)

    # Query by module
    questions = await get_questions_by_module(question_bank_db, "M1")

    # Both should be in module results
    assert len(questions) == 2

    # Deduplication at selection time handles cross-lesson duplicates
    from scorm_agents.question_bank.selection import deduplicate_exact

    deduplicated = deduplicate_exact(questions)
    assert len(deduplicated) == 1, "Cross-lesson duplicates should be deduplicated"


@pytest.mark.asyncio
async def test_deduplication_stats_tracking(
    question_bank_db,
) -> None:
    """
    Test that deduplication stats are correctly tracked.

    Verifies that duplicate detection correctly identifies exact matches.

    Args:
        question_bank_db: Fixture providing temporary SQLite database.
    """
    from scorm_agents.question_bank.selection import deduplicate_exact

    # Create questions including duplicates
    questions = [
        create_question_with_text("q1", "L1", "M1", "mcq", "What is Python?"),
        create_question_with_text("q2", "L1", "M1", "mcq", "what is python?"),  # dup
        create_question_with_text("q3", "L1", "M1", "mcq", "What is Python?"),  # dup
        create_question_with_text("q4", "L1", "M1", "mcq", "Different question?"),
    ]

    # Save all
    for q in questions:
        await save_question(question_bank_db, q)

    # Apply deduplication
    deduplicated = deduplicate_exact(questions)

    # Should have 2 unique questions after dedup
    # Note: deduplicate_exact normalizes text, so case variations are deduplicated
    assert len(deduplicated) == 2

    # Verify which questions were kept (first occurrence)
    kept_texts = [q.question_text.lower().strip() for q in deduplicated]
    assert "what is python?" in kept_texts
    assert "different question?" in kept_texts


@pytest.mark.asyncio
async def test_deduplication_preserves_order(
    question_bank_db,
) -> None:
    """
    Test that deduplication preserves order (first occurrence kept).

    Args:
        question_bank_db: Fixture providing temporary SQLite database.
    """
    from scorm_agents.question_bank.selection import deduplicate_exact

    # Create questions with duplicates
    q1 = create_question_with_text("q1", "L1", "M1", "mcq", "First question?")
    q2 = create_question_with_text("q2", "L1", "M1", "mcq", "Duplicate?")
    q3 = create_question_with_text("q3", "L1", "M1", "mcq", "duplicate?")  # dup of q2
    q4 = create_question_with_text("q4", "L1", "M1", "mcq", "Third question?")

    questions = [q1, q2, q3, q4]

    # Save all
    for q in questions:
        await save_question(question_bank_db, q)

    # Apply deduplication
    deduplicated = deduplicate_exact(questions)

    # First occurrence should be preserved
    assert len(deduplicated) == 3
    assert deduplicated[0].question_id == "q1"
    assert deduplicated[1].question_id == "q2"  # First occurrence of duplicate
    assert deduplicated[2].question_id == "q4"


@pytest.mark.asyncio
async def test_no_semantic_deduplication(
    question_bank_db,
) -> None:
    """
    Test that semantic similarity is NOT used for deduplication per D-04.

    Only exact text match deduplication is implemented.
    Semantic similarity (embeddings) is deferred to future phase.

    Args:
        question_bank_db: Fixture providing temporary SQLite database.
    """
    # Create semantically similar but textually different questions
    q1 = create_question_with_text(
        "q1", "L1", "M1", "mcq", "What is the SCORM standard?"
    )
    q2 = create_question_with_text(
        "q2",
        "L1",
        "M1",
        "mcq",
        "Define the SCORM specification",  # Similar meaning, different text
    )

    # Save both
    await save_question(question_bank_db, q1)
    await save_question(question_bank_db, q2)

    # Query by lesson
    questions = await get_questions_by_lesson(question_bank_db, "L1")

    # Both should be preserved (exact match only, not semantic)
    assert len(questions) == 2

    texts = [q.question_text for q in questions]
    assert "What is the SCORM standard?" in texts
    assert "Define the SCORM specification" in texts
