"""Tests for Question Bank database operations per QBANK-01."""

from __future__ import annotations

import pytest
import aiosqlite

from datetime import datetime

from scorm_agents.question_bank.db import (
    init_db,
    save_question,
    save_mcq_options,
    save_matching_pairs,
    get_questions_by_lesson,
    get_questions_by_module,
    increment_usage_counter,
    delete_question,
)
from scorm_agents.question_bank.schema import (
    Question,
    MCQOption,
    MatchingPair,
)


@pytest.mark.asyncio
async def test_init_db_creates_database_file(tmp_path):
    """
    Verify: init_db() creates question_bank.db file at configured path.

    Expected: Database file exists after init_db() call.
    Implementation: src/scorm_agents/question_bank/db.py init_db() in 05-01.
    """
    db_path = tmp_path / "test_question_bank.db"
    db = await init_db(str(db_path))

    # Verify file exists
    assert db_path.exists()

    # Cleanup
    await db.close()


@pytest.mark.asyncio
async def test_init_db_enables_wal_mode(tmp_path):
    """
    Verify: Database initializes with WAL mode enabled per D-04.

    Expected: PRAGMA journal_mode returns 'wal' after init.
    Implementation: PRAGMA journal_mode=WAL executed in init_db().
    """
    db_path = tmp_path / "test_question_bank.db"
    db = await init_db(str(db_path))

    # Verify WAL mode is enabled
    async with db.execute("PRAGMA journal_mode") as cursor:
        row = await cursor.fetchone()
        assert row[0].lower() == "wal"

    # Cleanup
    await db.close()


@pytest.mark.asyncio
async def test_schema_version_table_created(tmp_path):
    """
    Verify: Migration system creates schema_version tracking table.

    Expected: schema_version table exists with id=1, version=0 initially.
    Implementation: _ensure_schema_version_table() in migrations.py.
    """
    db_path = tmp_path / "test_question_bank.db"
    db = await init_db(str(db_path))

    # Verify schema_version table exists
    async with db.execute(
        "SELECT name FROM sqlite_master WHERE type='table' AND name='schema_version'"
    ) as cursor:
        row = await cursor.fetchone()
        assert row is not None
        assert row[0] == "schema_version"

    # Verify initial version row exists
    async with db.execute("SELECT id, version FROM schema_version") as cursor:
        row = await cursor.fetchone()
        assert row is not None
        assert row["id"] == 1
        assert row["version"] >= 0  # Should be 0 or higher after migrations

    # Cleanup
    await db.close()


@pytest.mark.asyncio
async def test_migrations_run_on_init(tmp_path):
    """
    Verify: run_migrations() applies pending migrations in order.

    Expected: After init_db(), schema_version reflects latest migration.
    Implementation: run_migrations() called in init_db().
    """
    db_path = tmp_path / "test_question_bank.db"
    db = await init_db(str(db_path))

    # Verify schema_version reflects at least migration 1 (initial schema)
    async with db.execute("SELECT version FROM schema_version WHERE id = 1") as cursor:
        row = await cursor.fetchone()
        assert row is not None
        assert row[0] >= 1  # Should have at least migration 1 applied

    # Cleanup
    await db.close()


@pytest.mark.asyncio
async def test_save_question_stores_all_metadata(tmp_path):
    """
    Verify: save_question() stores question with all QBANK-03 metadata.

    Expected: Question retrievable with lesson_id, module_id, course_id,
             question_type, difficulty, quality_score, generation_pass.
    Implementation: save_question() CRUD operation in db.py.
    """
    db_path = tmp_path / "test_question_bank.db"
    db = await init_db(str(db_path))

    # Create a test question
    question = Question(
        question_id="test-q-1",
        lesson_id="lesson-1",
        module_id="module-1",
        course_id="course-1",
        question_type="mcq",
        difficulty="medium",
        quality_score=4.5,
        question_text="Test question text",
        correct_answer="Correct answer",
        created_at=datetime.now().isoformat(),
        used_in_tests=0,
        generation_pass=2,
    )

    # Save the question
    saved_id = await save_question(db, question)
    assert saved_id == "test-q-1"

    # Verify question exists in database
    async with db.execute(
        "SELECT * FROM questions WHERE question_id = ?", ("test-q-1",)
    ) as cursor:
        row = await cursor.fetchone()
        assert row is not None
        assert row["lesson_id"] == "lesson-1"
        assert row["module_id"] == "module-1"
        assert row["course_id"] == "course-1"
        assert row["question_type"] == "mcq"
        assert row["difficulty"] == "medium"
        assert row["quality_score"] == 4.5
        assert row["generation_pass"] == 2

    # Cleanup
    await db.close()


@pytest.mark.asyncio
async def test_save_mcq_options_links_to_question(tmp_path):
    """
    Verify: save_mcq_options() stores options linked to question_id.

    Expected: Options retrievable via question_id foreign key.
    Implementation: save_mcq_options() CRUD operation in db.py.
    """
    db_path = tmp_path / "test_question_bank.db"
    db = await init_db(str(db_path))

    # First create a question
    question = Question(
        question_id="test-q-2",
        lesson_id="lesson-1",
        module_id="module-1",
        course_id="course-1",
        question_type="mcq",
        difficulty="easy",
        quality_score=3.0,
        question_text="MCQ Test",
        correct_answer="A",
        created_at=datetime.now().isoformat(),
    )
    await save_question(db, question)

    # Create and save options
    options = [
        MCQOption(
            option_id="opt-1",
            question_id="test-q-2",
            option_text="Option A",
            is_correct=True,
            display_order=0,
        ),
        MCQOption(
            option_id="opt-2",
            question_id="test-q-2",
            option_text="Option B",
            is_correct=False,
            display_order=1,
        ),
    ]

    await save_mcq_options(db, "test-q-2", options)

    # Verify options exist in database
    async with db.execute(
        "SELECT COUNT(*) FROM mcq_options WHERE question_id = ?", ("test-q-2",)
    ) as cursor:
        row = await cursor.fetchone()
        assert row[0] == 2

    # Cleanup
    await db.close()


@pytest.mark.asyncio
async def test_get_questions_by_lesson_retrieval(tmp_path):
    """
    Verify: get_questions_by_lesson() retrieves all questions for a lesson.

    Expected: Returns list[Question] filtered by lesson_id.
    Implementation: get_questions_by_lesson() query in db.py.
    """
    db_path = tmp_path / "test_question_bank.db"
    db = await init_db(str(db_path))

    # Create questions for different lessons
    for i in range(3):
        question = Question(
            question_id=f"lesson-q-{i}",
            lesson_id="target-lesson",
            module_id="module-1",
            course_id="course-1",
            question_type="mcq",
            difficulty="easy",
            quality_score=3.0,
            question_text=f"Question {i}",
            correct_answer=f"Answer {i}",
            created_at=datetime.now().isoformat(),
        )
        await save_question(db, question)

    # Create a question in a different lesson
    other_question = Question(
        question_id="other-lesson-q",
        lesson_id="other-lesson",
        module_id="module-1",
        course_id="course-1",
        question_type="mcq",
        difficulty="easy",
        quality_score=3.0,
        question_text="Other question",
        correct_answer="Other answer",
        created_at=datetime.now().isoformat(),
    )
    await save_question(db, other_question)

    # Retrieve questions for target lesson
    questions = await get_questions_by_lesson(db, "target-lesson")

    # Verify we got the right questions
    assert len(questions) == 3
    for q in questions:
        assert q.lesson_id == "target-lesson"

    # Cleanup
    await db.close()


@pytest.mark.asyncio
async def test_increment_usage_counter(tmp_path):
    """
    Verify: increment_usage_counter() updates used_in_tests counter.

    Expected: used_in_tests increments by 1 after call.
    Implementation: increment_usage_counter() in db.py.
    """
    db_path = tmp_path / "test_question_bank.db"
    db = await init_db(str(db_path))

    # Create a question
    question = Question(
        question_id="usage-q",
        lesson_id="lesson-1",
        module_id="module-1",
        course_id="course-1",
        question_type="mcq",
        difficulty="easy",
        quality_score=3.0,
        question_text="Usage test question",
        correct_answer="Answer",
        created_at=datetime.now().isoformat(),
        used_in_tests=0,
    )
    await save_question(db, question)

    # Increment usage counter
    await increment_usage_counter(db, "usage-q")
    await increment_usage_counter(db, "usage-q")

    # Verify counter was incremented
    async with db.execute(
        "SELECT used_in_tests FROM questions WHERE question_id = ?", ("usage-q",)
    ) as cursor:
        row = await cursor.fetchone()
        assert row[0] == 2

    # Cleanup
    await db.close()


@pytest.mark.asyncio
async def test_foreign_key_cascade_delete(tmp_path):
    """
    Verify: ON DELETE CASCADE removes options/pairs when question deleted.

    Expected: Deleting question removes related mcq_options and matching_pairs.
    Implementation: Foreign key constraints in schema SQL.
    """
    db_path = tmp_path / "test_question_bank.db"
    db = await init_db(str(db_path))

    # Create a question with options
    question = Question(
        question_id="cascade-q",
        lesson_id="lesson-1",
        module_id="module-1",
        course_id="course-1",
        question_type="mcq",
        difficulty="easy",
        quality_score=3.0,
        question_text="Cascade test",
        correct_answer="A",
        created_at=datetime.now().isoformat(),
    )
    await save_question(db, question)

    options = [
        MCQOption(
            option_id="cascade-opt-1",
            question_id="cascade-q",
            option_text="Option A",
            is_correct=True,
            display_order=0,
        ),
        MCQOption(
            option_id="cascade-opt-2",
            question_id="cascade-q",
            option_text="Option B",
            is_correct=False,
            display_order=1,
        ),
    ]
    await save_mcq_options(db, "cascade-q", options)

    # Create matching pairs
    pairs = [
        MatchingPair(
            pair_id="cascade-pair-1",
            question_id="cascade-q",
            left_text="Left 1",
            right_text="Right 1",
            display_order=0,
        ),
    ]
    await save_matching_pairs(db, "cascade-q", pairs)

    # Verify options and pairs exist
    async with db.execute(
        "SELECT COUNT(*) FROM mcq_options WHERE question_id = ?", ("cascade-q",)
    ) as cursor:
        row = await cursor.fetchone()
        assert row[0] == 2

    async with db.execute(
        "SELECT COUNT(*) FROM matching_pairs WHERE question_id = ?", ("cascade-q",)
    ) as cursor:
        row = await cursor.fetchone()
        assert row[0] == 1

    # Delete the question
    await delete_question(db, "cascade-q")

    # Verify question is deleted
    async with db.execute(
        "SELECT COUNT(*) FROM questions WHERE question_id = ?", ("cascade-q",)
    ) as cursor:
        row = await cursor.fetchone()
        assert row[0] == 0

    # Verify options are cascade deleted
    async with db.execute(
        "SELECT COUNT(*) FROM mcq_options WHERE question_id = ?", ("cascade-q",)
    ) as cursor:
        row = await cursor.fetchone()
        assert row[0] == 0

    # Verify pairs are cascade deleted
    async with db.execute(
        "SELECT COUNT(*) FROM matching_pairs WHERE question_id = ?", ("cascade-q",)
    ) as cursor:
        row = await cursor.fetchone()
        assert row[0] == 0

    # Cleanup
    await db.close()
