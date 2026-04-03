"""Tests for Question Bank database operations per QBANK-01."""

from __future__ import annotations

import pytest
import aiosqlite


@pytest.mark.skip(reason="Wave 1 implementation needed - 05-01-02")
@pytest.mark.asyncio
async def test_init_db_creates_database_file():
    """
    Verify: init_db() creates question_bank.db file at configured path.

    Expected: Database file exists after init_db() call.
    Implementation: src/scorm_agents/question_bank/db.py init_db() in 05-01.
    """
    pass


@pytest.mark.skip(reason="Wave 1 implementation needed - 05-01-02")
@pytest.mark.asyncio
async def test_init_db_enables_wal_mode():
    """
    Verify: Database initializes with WAL mode enabled per D-04.

    Expected: PRAGMA journal_mode returns 'wal' after init.
    Implementation: PRAGMA journal_mode=WAL executed in init_db().
    """
    pass


@pytest.mark.skip(reason="Wave 1 implementation needed - 05-01-02")
@pytest.mark.asyncio
async def test_schema_version_table_created():
    """
    Verify: Migration system creates schema_version tracking table.

    Expected: schema_version table exists with id=1, version=0 initially.
    Implementation: _ensure_schema_version_table() in migrations.py.
    """
    pass


@pytest.mark.skip(reason="Wave 1 implementation needed - 05-01-02")
@pytest.mark.asyncio
async def test_migrations_run_on_init():
    """
    Verify: run_migrations() applies pending migrations in order.

    Expected: After init_db(), schema_version reflects latest migration.
    Implementation: run_migrations() called in init_db().
    """
    pass


@pytest.mark.skip(reason="Wave 1 implementation needed - 05-01-02")
@pytest.mark.asyncio
async def test_save_question_stores_all_metadata():
    """
    Verify: save_question() stores question with all QBANK-03 metadata.

    Expected: Question retrievable with lesson_id, module_id, course_id,
             question_type, difficulty, quality_score, generation_pass.
    Implementation: save_question() CRUD operation in db.py.
    """
    pass


@pytest.mark.skip(reason="Wave 1 implementation needed - 05-01-02")
@pytest.mark.asyncio
async def test_save_mcq_options_links_to_question():
    """
    Verify: save_mcq_options() stores options linked to question_id.

    Expected: Options retrievable via question_id foreign key.
    Implementation: save_mcq_options() CRUD operation in db.py.
    """
    pass


@pytest.mark.skip(reason="Wave 1 implementation needed - 05-01-02")
@pytest.mark.asyncio
async def test_get_questions_by_lesson_retrieval():
    """
    Verify: get_questions_by_lesson() retrieves all questions for a lesson.

    Expected: Returns list[Question] filtered by lesson_id.
    Implementation: get_questions_by_lesson() query in db.py.
    """
    pass


@pytest.mark.skip(reason="Wave 1 implementation needed - 05-01-02")
@pytest.mark.asyncio
async def test_increment_usage_counter():
    """
    Verify: increment_usage_counter() updates used_in_tests counter.

    Expected: used_in_tests increments by 1 after call.
    Implementation: increment_usage_counter() in db.py.
    """
    pass


@pytest.mark.skip(reason="Wave 1 implementation needed - 05-01-02")
@pytest.mark.asyncio
async def test_foreign_key_cascade_delete():
    """
    Verify: ON DELETE CASCADE removes options/pairs when question deleted.

    Expected: Deleting question removes related mcq_options and matching_pairs.
    Implementation: Foreign key constraints in schema SQL.
    """
    pass
