"""Batch question storage with metadata enrichment per QBANK-03."""

from __future__ import annotations

import json
import logging
import uuid
from datetime import datetime, timezone
from typing import TYPE_CHECKING

import aiosqlite

from scorm_agents.assessment.schema import (
    MCQQuestion,
    MatchingQuestion,
    TrueFalseQuestion,
)
from scorm_agents.question_bank.schema import MCQOption, MatchingPair, Question

if TYPE_CHECKING:
    from scorm_agents.config import Settings

logger = logging.getLogger(__name__)


def _serialize_correct_answer(question: Question) -> str:
    """Serialize correct answer based on question type.

    Args:
        question: Question object with correct_answer field.

    Returns:
        Serialized correct answer string:
        - MCQ: option_id of correct option
        - True/False: "true" or "false"
        - Matching: JSON string of pair order.
    """
    return question.correct_answer


def _extract_mcq_options(question: MCQQuestion, question_id: str) -> list[MCQOption]:
    """Extract MCQ options from a raw MCQ question.

    Args:
        question: Raw MCQ question from LLM.
        question_id: Parent question ID to link options.

    Returns:
        List of MCQOption objects.
    """
    options: list[MCQOption] = []

    for idx, opt in enumerate(question.options):
        option_id = str(uuid.uuid4())
        option = MCQOption(
            option_id=option_id,
            question_id=question_id,
            option_text=opt.text,
            is_correct=opt.is_correct,
            display_order=idx,
        )
        options.append(option)

    return options


def _extract_matching_pairs(
    question: MatchingQuestion, question_id: str
) -> list[MatchingPair]:
    """Extract matching pairs from a raw Matching question.

    Args:
        question: Raw Matching question from LLM.
        question_id: Parent question ID to link pairs.

    Returns:
        List of MatchingPair objects.
    """
    pairs: list[MatchingPair] = []

    for idx, pair in enumerate(question.pairs):
        pair_id = str(uuid.uuid4())
        mp = MatchingPair(
            pair_id=pair_id,
            question_id=question_id,
            left_text=pair.left,
            right_text=pair.right,
            display_order=idx,
        )
        pairs.append(mp)

    return pairs


async def save_questions_batch(
    db: aiosqlite.Connection,
    questions: list[Question],
    mcq_options_map: dict[str, list[MCQOption]],
    matching_pairs_map: dict[str, list[MatchingPair]],
) -> list[str]:
    """Save multiple questions with their options/pairs in a single transaction.

    Args:
        db: Database connection.
        questions: List of Question objects to save.
        mcq_options_map: Dict mapping question_id to MCQOption list.
        matching_pairs_map: Dict mapping question_id to MatchingPair list.

    Returns:
        List of saved question_ids.

    Raises:
        Exception: If database operation fails (rollback ensures atomicity).
    """
    saved_ids: list[str] = []

    try:
        # Begin transaction
        await db.execute("BEGIN TRANSACTION")

        for question in questions:
            # Generate UUID if not present
            if not question.question_id:
                question.question_id = str(uuid.uuid4())

            # Ensure created_at is set
            if not question.created_at:
                question.created_at = datetime.now(timezone.utc).isoformat()

            # Insert question
            await db.execute(
                """
                INSERT INTO questions (
                    question_id, lesson_id, module_id, course_id, question_type,
                    difficulty, quality_score, question_text, correct_answer,
                    created_at, used_in_tests, generation_pass, language
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                ON CONFLICT(question_id) DO UPDATE SET
                    lesson_id = excluded.lesson_id,
                    module_id = excluded.module_id,
                    course_id = excluded.course_id,
                    question_type = excluded.question_type,
                    difficulty = excluded.difficulty,
                    quality_score = excluded.quality_score,
                    question_text = excluded.question_text,
                    correct_answer = excluded.correct_answer,
                    created_at = excluded.created_at,
                    used_in_tests = excluded.used_in_tests,
                    generation_pass = excluded.generation_pass,
                    language = excluded.language
                """,
                (
                    question.question_id,
                    question.lesson_id,
                    question.module_id,
                    question.course_id,
                    question.question_type,
                    question.difficulty,
                    question.quality_score,
                    question.question_text,
                    _serialize_correct_answer(question),
                    question.created_at,
                    question.used_in_tests,
                    question.generation_pass,
                    getattr(question, "language", "ru"),
                ),
            )

            saved_ids.append(question.question_id)

            # Insert MCQ options if present
            if (
                question.question_type == "mcq"
                and question.question_id in mcq_options_map
            ):
                # Clear existing options first (replace strategy)
                await db.execute(
                    "DELETE FROM mcq_options WHERE question_id = ?",
                    (question.question_id,),
                )

                options = mcq_options_map[question.question_id]
                for option in options:
                    await db.execute(
                        """
                        INSERT INTO mcq_options (
                            option_id, question_id, option_text, is_correct, display_order
                        ) VALUES (?, ?, ?, ?, ?)
                        """,
                        (
                            option.option_id or str(uuid.uuid4()),
                            option.question_id,
                            option.option_text,
                            1 if option.is_correct else 0,
                            option.display_order,
                        ),
                    )

            # Insert matching pairs if present
            if (
                question.question_type == "matching"
                and question.question_id in matching_pairs_map
            ):
                # Clear existing pairs first (replace strategy)
                await db.execute(
                    "DELETE FROM matching_pairs WHERE question_id = ?",
                    (question.question_id,),
                )

                pairs = matching_pairs_map[question.question_id]
                for pair in pairs:
                    await db.execute(
                        """
                        INSERT INTO matching_pairs (
                            pair_id, question_id, left_text, right_text, display_order
                        ) VALUES (?, ?, ?, ?, ?)
                        """,
                        (
                            pair.pair_id or str(uuid.uuid4()),
                            pair.question_id,
                            pair.left_text,
                            pair.right_text,
                            pair.display_order,
                        ),
                    )

        # Commit transaction
        await db.commit()
        logger.info(
            "Batch saved %d questions (%d MCQ, %d TF, %d Matching)",
            len(questions),
            sum(1 for q in questions if q.question_type == "mcq"),
            sum(1 for q in questions if q.question_type == "true_false"),
            sum(1 for q in questions if q.question_type == "matching"),
        )

        return saved_ids

    except Exception as e:
        # Rollback on error
        await db.rollback()
        logger.error("Failed to save questions batch: %s", e)
        raise


async def enrich_and_store_questions(
    db: aiosqlite.Connection,
    raw_questions: list[Question],
    lesson_id: str,
    module_id: str,
    course_id: str,
    language: str = "en",
    difficulty: str = "medium",
    mcq_options_map: dict[str, list[MCQOption]] | None = None,
    matching_pairs_map: dict[str, list[MatchingPair]] | None = None,
) -> list[str]:
    """Enrich questions with metadata and store them.

    This is the main orchestrator function that takes raw generated questions,
    enriches them with QBANK-03 metadata, and stores them in the database.

    Args:
        db: Database connection.
        raw_questions: List of Question objects from generation.
        lesson_id: Lesson identifier.
        module_id: Module identifier.
        course_id: Course identifier.
        language: Language code ('ru' or 'kk') — stored in the database and used for language-filtered selection.
        difficulty: Difficulty level ('easy', 'medium', 'hard').
        mcq_options_map: Optional dict of MCQ options per question_id.
        matching_pairs_map: Optional dict of matching pairs per question_id.

    Returns:
        List of saved question_ids.
    """
    now = datetime.now(timezone.utc).isoformat()

    # Enrich questions with metadata
    enriched_questions: list[Question] = []
    for question in raw_questions:
        # Ensure all metadata fields are populated
        if not question.question_id:
            question.question_id = str(uuid.uuid4())

        enriched = Question(
            question_id=question.question_id,
            lesson_id=lesson_id,
            module_id=module_id,
            course_id=course_id,
            question_type=question.question_type,
            difficulty=difficulty,
            quality_score=3.0,  # Placeholder, will be LLM-rated in Phase 6 per PIPE-03
            question_text=question.question_text,
            correct_answer=question.correct_answer,
            created_at=question.created_at or now,
            used_in_tests=0,
            generation_pass=question.generation_pass,
            language=language,
        )
        enriched_questions.append(enriched)

    # Call batch storage
    mcq_opts = mcq_options_map or {}
    match_pairs = matching_pairs_map or {}

    saved_ids = await save_questions_batch(
        db=db,
        questions=enriched_questions,
        mcq_options_map=mcq_opts,
        matching_pairs_map=match_pairs,
    )

    logger.info(
        "Enriched and stored %d questions for lesson %s (language: %s, difficulty: %s)",
        len(saved_ids),
        lesson_id,
        language,
        difficulty,
    )

    return saved_ids
