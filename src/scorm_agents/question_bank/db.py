"""Async SQLite database layer for the Question Bank.

This module provides CRUD operations for questions, MCQ options, and matching pairs.
Uses WAL mode for concurrent access per D-04.
"""

from __future__ import annotations

import logging
import os
import uuid
from datetime import datetime, timezone
from pathlib import Path
from typing import TYPE_CHECKING

import aiosqlite

from scorm_agents.question_bank.migrations import run_migrations
from scorm_agents.question_bank.queries import (
    COUNT_QUESTIONS_BY_LESSON,
    COUNT_QUESTIONS_BY_MODULE,
    COUNT_QUESTIONS_BY_MODULE_TYPE,
    DELETE_QUESTION,
    INSERT_MCQ_OPTION,
    INSERT_MATCHING_PAIR,
    INSERT_QUESTION,
    SCHEMA_STATEMENTS,
    SELECT_MCQ_OPTIONS_BY_QUESTION,
    SELECT_MATCHING_PAIRS_BY_QUESTION,
    SELECT_QUESTIONS_BY_LESSON,
    SELECT_QUESTIONS_BY_MODULE,
    SELECT_QUESTIONS_BY_MODULE_COURSE,
    SELECT_QUESTIONS_BY_MODULE_COURSE_LANG,
    SELECT_QUESTIONS_BY_MODULE_COURSE_TYPE,
    SELECT_QUESTIONS_BY_MODULE_COURSE_TYPE_LANG,
    SELECT_QUESTIONS_BY_MODULE_LANG,
    SELECT_QUESTIONS_BY_MODULE_TYPE,
    SELECT_QUESTIONS_BY_MODULE_TYPE_LANG,
    UPDATE_QUESTION_USAGE,
)

if TYPE_CHECKING:
    from scorm_agents.config import Settings
    from scorm_agents.question_bank.schema import MCQOption, MatchingPair, Question

logger = logging.getLogger(__name__)


def _now_iso() -> str:
    """Return current UTC time as ISO format string."""
    return datetime.now(timezone.utc).isoformat()


def _generate_uuid() -> str:
    """Generate a unique UUID string."""
    return str(uuid.uuid4())


def get_db_path(settings: "Settings") -> str:
    """Get the path to the question bank database.

    Uses the question_bank_db_path from settings, defaulting to data/question_bank.db.
    """
    # Check if the settings has question_bank_db_path attribute
    if hasattr(settings, "question_bank_db_path"):
        return settings.question_bank_db_path
    # Fallback to default location
    return "data/question_bank.db"


async def init_db(
    db_path: str | None = None, settings: "Settings | None" = None
) -> aiosqlite.Connection:
    """Open (or create) the Question Bank database and ensure schema exists.

    WAL mode is enabled for concurrent reads per D-04.
    Migrations are applied automatically to handle schema updates per D-05.

    Args:
        db_path: Path to database file. If None, uses settings or default.
        settings: Settings object to get database path from.

    Returns:
        Initialized database connection with row_factory set.
    """
    if db_path is None:
        if settings is not None:
            db_path = get_db_path(settings)
        else:
            db_path = "data/question_bank.db"

    # Ensure directory exists
    os.makedirs(os.path.dirname(db_path) or ".", exist_ok=True)

    # Connect to database
    db = await aiosqlite.connect(db_path)
    db.row_factory = aiosqlite.Row

    # Enable WAL mode per D-04
    await db.execute("PRAGMA journal_mode=WAL")
    await db.execute("PRAGMA foreign_keys=ON")

    # Apply initial schema (creates tables if they don't exist)
    # Execute each statement in order (tables first, then indexes, then data)
    for statement in SCHEMA_STATEMENTS:
        try:
            await db.execute(statement)
        except Exception as e:
            # Log but continue - IF NOT EXISTS clauses should prevent errors
            logger.debug(f"Schema statement note: {e}")

    await db.commit()

    # Run migrations per D-05
    await run_migrations(db)

    logger.info(f"Question Bank database initialized at {db_path}")
    return db


# ── Question CRUD Operations ───────────────────────────────────────────


async def save_question(db: aiosqlite.Connection, question: "Question") -> str:
    """Save a question to the database.

    If the question already exists (by question_id), it will be updated.

    Args:
        db: Database connection.
        question: Question object to save.

    Returns:
        The question_id of the saved question.
    """
    params = (
        question.question_id,
        question.lesson_id,
        question.module_id,
        question.course_id,
        question.question_type,
        question.difficulty,
        question.quality_score,
        question.question_text,
        question.correct_answer,
        question.created_at,
        question.used_in_tests,
        question.generation_pass,
        getattr(question, "language", "ru"),
    )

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
        params,
    )
    await db.commit()
    logger.debug(f"Saved question {question.question_id}")
    return question.question_id


async def save_mcq_options(
    db: aiosqlite.Connection, question_id: str, options: list["MCQOption"]
) -> None:
    """Save MCQ options for a question.

    Existing options for this question are deleted first (replace strategy).

    Args:
        db: Database connection.
        question_id: ID of the parent question.
        options: List of MCQOption objects to save.
    """
    # Delete existing options for this question
    await db.execute(
        "DELETE FROM mcq_options WHERE question_id = ?",
        (question_id,),
    )

    # Insert new options
    for option in options:
        await db.execute(
            INSERT_MCQ_OPTION,
            (
                option.option_id or _generate_uuid(),
                question_id,
                option.option_text,
                1 if option.is_correct else 0,
                option.display_order,
            ),
        )

    await db.commit()
    logger.debug(f"Saved {len(options)} MCQ options for question {question_id}")


async def save_matching_pairs(
    db: aiosqlite.Connection, question_id: str, pairs: list["MatchingPair"]
) -> None:
    """Save matching pairs for a question.

    Existing pairs for this question are deleted first (replace strategy).

    Args:
        db: Database connection.
        question_id: ID of the parent question.
        pairs: List of MatchingPair objects to save.
    """
    # Delete existing pairs for this question
    await db.execute(
        "DELETE FROM matching_pairs WHERE question_id = ?",
        (question_id,),
    )

    # Insert new pairs
    for pair in pairs:
        await db.execute(
            INSERT_MATCHING_PAIR,
            (
                pair.pair_id or _generate_uuid(),
                question_id,
                pair.left_text,
                pair.right_text,
                pair.display_order,
            ),
        )

    await db.commit()
    logger.debug(f"Saved {len(pairs)} matching pairs for question {question_id}")


def _row_to_question(row: aiosqlite.Row) -> "Question":
    """Convert a database row to a Question object."""
    from scorm_agents.question_bank.schema import Question

    return Question(
        question_id=row["question_id"],
        lesson_id=row["lesson_id"],
        module_id=row["module_id"],
        course_id=row["course_id"],
        question_type=row["question_type"],
        difficulty=row["difficulty"],
        quality_score=float(row["quality_score"]),
        question_text=row["question_text"],
        correct_answer=row["correct_answer"],
        created_at=row["created_at"],
        used_in_tests=row["used_in_tests"],
        generation_pass=row["generation_pass"],
    )


async def get_questions_by_lesson(
    db: aiosqlite.Connection, lesson_id: str
) -> list["Question"]:
    """Get all questions for a specific lesson.

    Args:
        db: Database connection.
        lesson_id: ID of the lesson to get questions for.

    Returns:
        List of Question objects, ordered by creation date (newest first).
    """
    from scorm_agents.question_bank.schema import Question

    cursor = await db.execute(SELECT_QUESTIONS_BY_LESSON, (lesson_id,))
    rows = await cursor.fetchall()
    return [_row_to_question(row) for row in rows]


async def get_questions_by_module(
    db: aiosqlite.Connection,
    module_id: str,
    question_type: str | None = None,
    language: str | None = None,
    course_id: str | None = None,
) -> list["Question"]:
    """Get all questions for a specific module.

    Args:
        db: Database connection.
        module_id: ID of the module to get questions for.
        question_type: Optional filter by question type ('mcq', 'true_false', 'matching').
        language: Optional filter by language ('ru' or 'kk').
        course_id: Optional filter by course. STRONGLY recommended: the bank is a
            shared persistent DB and module_id ("module_0", ...) is reused across
            courses, so omitting course_id can return another course's questions.

    Returns:
        List of Question objects, ordered by creation date (newest first).
    """
    from scorm_agents.question_bank.schema import Question

    if course_id is not None:
        if question_type and language:
            cursor = await db.execute(
                SELECT_QUESTIONS_BY_MODULE_COURSE_TYPE_LANG,
                (module_id, course_id, question_type, language),
            )
        elif question_type:
            cursor = await db.execute(
                SELECT_QUESTIONS_BY_MODULE_COURSE_TYPE,
                (module_id, course_id, question_type),
            )
        elif language:
            cursor = await db.execute(
                SELECT_QUESTIONS_BY_MODULE_COURSE_LANG, (module_id, course_id, language)
            )
        else:
            cursor = await db.execute(
                SELECT_QUESTIONS_BY_MODULE_COURSE, (module_id, course_id)
            )
    elif question_type and language:
        cursor = await db.execute(
            SELECT_QUESTIONS_BY_MODULE_TYPE_LANG, (module_id, question_type, language)
        )
    elif question_type:
        cursor = await db.execute(
            SELECT_QUESTIONS_BY_MODULE_TYPE, (module_id, question_type)
        )
    elif language:
        cursor = await db.execute(
            SELECT_QUESTIONS_BY_MODULE_LANG, (module_id, language)
        )
    else:
        cursor = await db.execute(SELECT_QUESTIONS_BY_MODULE, (module_id,))

    rows = await cursor.fetchall()
    return [_row_to_question(row) for row in rows]


async def increment_usage_counter(db: aiosqlite.Connection, question_id: str) -> None:
    """Increment the usage counter for a question.

    Args:
        db: Database connection.
        question_id: ID of the question to update.
    """
    await db.execute(UPDATE_QUESTION_USAGE, (question_id,))
    await db.commit()
    logger.debug(f"Incremented usage counter for question {question_id}")


async def get_question_count_by_lesson(db: aiosqlite.Connection, lesson_id: str) -> int:
    """Get the count of questions for a lesson.

    Args:
        db: Database connection.
        lesson_id: ID of the lesson to count questions for.

    Returns:
        Number of questions for the lesson.
    """
    cursor = await db.execute(COUNT_QUESTIONS_BY_LESSON, (lesson_id,))
    row = await cursor.fetchone()
    return row[0] if row else 0


async def get_question_count_by_module(
    db: aiosqlite.Connection,
    module_id: str,
    question_type: str | None = None,
) -> int:
    """Get the count of questions for a module.

    Args:
        db: Database connection.
        module_id: ID of the module to count questions for.
        question_type: Optional filter by question type.

    Returns:
        Number of questions for the module.
    """
    if question_type:
        cursor = await db.execute(
            COUNT_QUESTIONS_BY_MODULE_TYPE, (module_id, question_type)
        )
    else:
        cursor = await db.execute(COUNT_QUESTIONS_BY_MODULE, (module_id,))

    row = await cursor.fetchone()
    return row[0] if row else 0


async def delete_question(db: aiosqlite.Connection, question_id: str) -> bool:
    """Delete a question and all its related options/pairs (cascade delete).

    Args:
        db: Database connection.
        question_id: ID of the question to delete.

    Returns:
        True if a question was deleted, False otherwise.
    """
    cursor = await db.execute(DELETE_QUESTION, (question_id,))
    await db.commit()
    deleted = cursor.rowcount > 0
    if deleted:
        logger.debug(f"Deleted question {question_id}")
    return deleted


async def get_mcq_options(
    db: aiosqlite.Connection, question_id: str
) -> list["MCQOption"]:
    """Get all MCQ options for a specific question.

    Args:
        db: Database connection.
        question_id: ID of the question to get options for.

    Returns:
        List of MCQOption objects ordered by display_order.
    """
    from scorm_agents.question_bank.schema import MCQOption

    cursor = await db.execute(SELECT_MCQ_OPTIONS_BY_QUESTION, (question_id,))
    rows = await cursor.fetchall()

    options = []
    for row in rows:
        options.append(
            MCQOption(
                option_id=row["option_id"],
                question_id=row["question_id"],
                option_text=row["option_text"],
                is_correct=bool(row["is_correct"]),
                display_order=row["display_order"],
            )
        )
    return options


async def get_matching_pairs(
    db: aiosqlite.Connection, question_id: str
) -> list["MatchingPair"]:
    """Get all matching pairs for a specific question.

    Args:
        db: Database connection.
        question_id: ID of the question to get pairs for.

    Returns:
        List of MatchingPair objects ordered by display_order.
    """
    from scorm_agents.question_bank.schema import MatchingPair

    cursor = await db.execute(SELECT_MATCHING_PAIRS_BY_QUESTION, (question_id,))
    rows = await cursor.fetchall()

    pairs = []
    for row in rows:
        pairs.append(
            MatchingPair(
                pair_id=row["pair_id"],
                question_id=row["question_id"],
                left_text=row["left_text"],
                right_text=row["right_text"],
                display_order=row["display_order"],
            )
        )
    return pairs
