"""Tests for database migration system.

Tests use REAL database (no mocks per TEST-01).
Covers: fresh database, old database (no language column), idempotency.
"""

from __future__ import annotations

import os
import tempfile

import pytest
import pytest_asyncio

import aiosqlite

from scorm_agents.bot.db import init_db
from scorm_agents.bot.migrations import (
    MIGRATIONS,
    run_migrations,
    _get_current_version,
    _ensure_schema_version_table,
)


@pytest_asyncio.fixture
async def temp_db():
    """Provide a temporary database connection without schema."""
    with tempfile.TemporaryDirectory() as d:
        db_path = os.path.join(d, "test.db")
        conn = await aiosqlite.connect(db_path)
        conn.row_factory = aiosqlite.Row
        yield conn
        await conn.close()


@pytest_asyncio.fixture
async def fresh_db():
    """Provide a temporary database with full schema via init_db."""
    with tempfile.TemporaryDirectory() as d:
        conn = await init_db(os.path.join(d, "test.db"))
        yield conn
        await conn.close()


class TestMigrationSystem:
    """Test the migration infrastructure."""

    @pytest.mark.asyncio
    async def test_migrations_list_exists(self) -> None:
        """MIGRATIONS list should be exported and contain at least 1 migration."""
        assert len(MIGRATIONS) >= 1
        assert MIGRATIONS[0][0] == 1  # First migration is version 1
        assert "language" in MIGRATIONS[0][1]  # First migration adds language

    @pytest.mark.asyncio
    async def test_get_current_version_returns_zero_for_new_db(self, temp_db) -> None:
        """New database without schema_version table should report version 0."""
        version = await _get_current_version(temp_db)
        assert version == 0

    @pytest.mark.asyncio
    async def test_ensure_schema_version_table_creates_table(self, temp_db) -> None:
        """_ensure_schema_version_table should create tracking table."""
        await _ensure_schema_version_table(temp_db)

        # Verify table exists
        cursor = await temp_db.execute(
            "SELECT name FROM sqlite_master WHERE type='table' AND name='schema_version'"
        )
        assert await cursor.fetchone() is not None

    @pytest.mark.asyncio
    async def test_version_tracking_updates_correctly(self, temp_db) -> None:
        """Version should update after running migrations with schema in place."""
        # Create minimal schema so migration can work
        await temp_db.execute("""
            CREATE TABLE users (id INTEGER PRIMARY KEY, full_name TEXT NOT NULL, registered_at TEXT NOT NULL)
        """)
        await temp_db.execute("""
            CREATE TABLE syllabus_config (
                id INTEGER PRIMARY KEY,
                user_id INTEGER NOT NULL,
                course_hours REAL DEFAULT 2.0,
                num_sections INTEGER DEFAULT 3,
                created_at TEXT NOT NULL
            )
        """)
        await temp_db.commit()

        await run_migrations(temp_db)
        version = await _get_current_version(temp_db)
        assert version == 1  # Should be at version 1 after migration #1


class TestFreshDatabase:
    """Test migration behavior on new databases created via init_db()."""

    @pytest.mark.asyncio
    async def test_init_db_creates_schema_version_table(self, fresh_db) -> None:
        """init_db() should create schema_version table via run_migrations()."""
        cursor = await fresh_db.execute(
            "SELECT name FROM sqlite_master WHERE type='table' AND name='schema_version'"
        )
        assert await cursor.fetchone() is not None

    @pytest.mark.asyncio
    async def test_init_db_sets_schema_version(self, fresh_db) -> None:
        """After init_db(), schema version should be set correctly."""
        version = await _get_current_version(fresh_db)
        # Should be at highest migration version
        expected_version = max(m[0] for m in MIGRATIONS)
        assert version == expected_version

    @pytest.mark.asyncio
    async def test_syllabus_config_has_language_column(self, fresh_db) -> None:
        """syllabus_config table should have language column after init_db()."""
        cursor = await fresh_db.execute(
            "SELECT name FROM pragma_table_info('syllabus_config') WHERE name='language'"
        )
        assert await cursor.fetchone() is not None

    @pytest.mark.asyncio
    async def test_can_insert_with_default_language(self, fresh_db) -> None:
        """Should be able to insert row and get default 'ru' language."""
        # Create a user first (FK constraint)
        await fresh_db.execute(
            "INSERT INTO users (id, full_name, registered_at) VALUES (?, ?, ?)",
            (12345, "Test User", "2026-03-31T10:00:00Z"),
        )
        await fresh_db.commit()

        # Insert syllabus config without specifying language
        await fresh_db.execute(
            "INSERT INTO syllabus_config (user_id, course_hours, num_sections, created_at) "
            "VALUES (?, ?, ?, ?)",
            (12345, 2.0, 3, "2026-03-31T10:00:00Z"),
        )
        await fresh_db.commit()

        # Verify default value
        cursor = await fresh_db.execute(
            "SELECT language FROM syllabus_config WHERE user_id = ?",
            (12345,),
        )
        row = await cursor.fetchone()
        assert row[0] == "ru"


class TestOldDatabaseMigration:
    """Test migration behavior on simulated 'old' database without language column."""

    @pytest.mark.asyncio
    async def test_migration_adds_language_column_to_old_db(self, temp_db) -> None:
        """Running migrations should add language column to old-style syllabus_config."""
        # Create users table (needed for FK)
        await temp_db.execute("""
            CREATE TABLE users (
                id INTEGER PRIMARY KEY,
                full_name TEXT NOT NULL,
                registered_at TEXT NOT NULL
            )
        """)

        # Create old-style syllabus_config WITHOUT language column
        await temp_db.execute("""
            CREATE TABLE syllabus_config (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER NOT NULL,
                course_hours REAL NOT NULL DEFAULT 2.0,
                num_sections INTEGER NOT NULL DEFAULT 3,
                created_at TEXT NOT NULL,
                UNIQUE(user_id)
            )
        """)
        await temp_db.commit()

        # Verify language column doesn't exist
        cursor = await temp_db.execute(
            "SELECT name FROM pragma_table_info('syllabus_config') WHERE name='language'"
        )
        assert await cursor.fetchone() is None

        # Run migrations
        await run_migrations(temp_db)

        # Verify language column now exists
        cursor = await temp_db.execute(
            "SELECT name FROM pragma_table_info('syllabus_config') WHERE name='language'"
        )
        assert await cursor.fetchone() is not None

    @pytest.mark.asyncio
    async def test_migration_updates_version_on_old_db(self, temp_db) -> None:
        """After migrating old database, version should be updated to 1."""
        # Create minimal schema
        await temp_db.execute("""
            CREATE TABLE users (id INTEGER PRIMARY KEY, full_name TEXT NOT NULL, registered_at TEXT NOT NULL)
        """)
        await temp_db.execute("""
            CREATE TABLE syllabus_config (
                id INTEGER PRIMARY KEY,
                user_id INTEGER NOT NULL,
                course_hours REAL DEFAULT 2.0,
                num_sections INTEGER DEFAULT 3,
                created_at TEXT NOT NULL
            )
        """)
        await temp_db.commit()

        # Run migrations
        await run_migrations(temp_db)

        # Verify version is updated
        version = await _get_current_version(temp_db)
        assert version == 1


class TestIdempotency:
    """Test that migrations are safe to run multiple times."""

    @pytest.mark.asyncio
    async def test_running_migrations_twice_is_safe(self, fresh_db) -> None:
        """Running migrations twice should not cause errors."""
        # First run already happened via init_db
        version_before = await _get_current_version(fresh_db)

        # Run again
        await run_migrations(fresh_db)

        # Version should be the same
        version_after = await _get_current_version(fresh_db)
        assert version_before == version_after

    @pytest.mark.asyncio
    async def test_add_language_column_migration_is_idempotent(self, temp_db) -> None:
        """Migration #1 should safely skip if column already exists."""
        # Create schema with language column
        await temp_db.execute("""
            CREATE TABLE users (id INTEGER PRIMARY KEY, full_name TEXT NOT NULL, registered_at TEXT NOT NULL)
        """)
        await temp_db.execute("""
            CREATE TABLE syllabus_config (
                id INTEGER PRIMARY KEY,
                user_id INTEGER NOT NULL,
                course_hours REAL DEFAULT 2.0,
                num_sections INTEGER DEFAULT 3,
                language TEXT NOT NULL DEFAULT 'ru',
                created_at TEXT NOT NULL
            )
        """)
        await temp_db.commit()

        # Run migrations - should not error even though column exists
        await run_migrations(temp_db)

        # Verify no duplicate column or error
        cursor = await temp_db.execute(
            "SELECT name FROM pragma_table_info('syllabus_config') WHERE name='language'"
        )
        rows = await cursor.fetchall()
        assert len(rows) == 1  # Only one language column


class TestIntegrationWithInitDb:
    """Test that init_db properly integrates migrations."""

    @pytest.mark.asyncio
    async def test_init_db_runs_migrations_automatically(self) -> None:
        """New database created via init_db() should have migrations applied."""
        with tempfile.TemporaryDirectory() as d:
            db_path = os.path.join(d, "auto.db")
            conn = await init_db(db_path)

            try:
                # Verify schema_version table exists
                cursor = await conn.execute(
                    "SELECT name FROM sqlite_master WHERE type='table' AND name='schema_version'"
                )
                assert await cursor.fetchone() is not None

                # Verify version is correct
                version = await _get_current_version(conn)
                assert version >= 1
            finally:
                await conn.close()
