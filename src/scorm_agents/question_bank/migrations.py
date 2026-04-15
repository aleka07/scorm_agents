"""SQLite migration system for the Question Bank database.

This module provides a lightweight migration framework with version tracking.
Migrations are applied automatically on startup via init_db().

Migration rules:
    - Each migration is an async function that takes a database connection
    - Migrations are applied in order by version number
    - Schema version is tracked in a separate table
    - Migrations are idempotent (safe to run multiple times)
    - Migration failures are logged but don't crash the application

Example:
    MIGRATIONS = [
        (1, "add_question_metadata", _add_question_metadata),
        (2, "add_quality_index", _add_quality_index),
    ]
"""

from __future__ import annotations

import logging
from typing import Callable, Coroutine

import aiosqlite

from scorm_agents.question_bank.queries import (
    CHECK_SCHEMA_VERSION_TABLE,
    GET_SCHEMA_VERSION,
    SCHEMA_STATEMENTS,
    SET_SCHEMA_VERSION,
)

logger = logging.getLogger(__name__)

# Type alias for migration functions
MigrationFunc = Callable[[aiosqlite.Connection], Coroutine[None, None, None]]


async def _ensure_schema_version_table(db: aiosqlite.Connection) -> None:
    """Create the schema_version tracking table if it doesn't exist.

    This function is idempotent - safe to call multiple times.
    The schema_version table tracks the current database schema version.
    """
    await db.execute("""
        CREATE TABLE IF NOT EXISTS schema_version (
            id INTEGER PRIMARY KEY CHECK (id = 1),
            version INTEGER NOT NULL DEFAULT 0
        )
    """)
    # Ensure there's a row for version tracking
    await db.execute("""
        INSERT OR IGNORE INTO schema_version (id, version) VALUES (1, 0)
    """)
    await db.commit()


async def _get_current_version(db: aiosqlite.Connection) -> int:
    """Get the current schema version.

    Returns:
        Current version number (0 if no migrations have been applied).
    """
    # Check if schema_version table exists
    cursor = await db.execute(
        "SELECT name FROM sqlite_master WHERE type='table' AND name='schema_version'"
    )
    if not await cursor.fetchone():
        return 0

    # Get version from existing table
    cursor = await db.execute("SELECT version FROM schema_version WHERE id = 1")
    row = await cursor.fetchone()
    return row[0] if row else 0


async def _set_version(db: aiosqlite.Connection, version: int) -> None:
    """Update the schema version after a successful migration.

    Args:
        db: Database connection.
        version: New version number to set.
    """
    await db.execute(
        "INSERT INTO schema_version (id, version) VALUES (1, ?) "
        "ON CONFLICT(id) DO UPDATE SET version = ?",
        (version, version),
    )
    await db.commit()


# ── Migration Functions ───────────────────────────────────────────────


async def _migration_001_initial_schema(db: aiosqlite.Connection) -> None:
    """Migration #1: Create initial Question Bank schema.

    This migration creates the three main tables:
    - questions: Main question storage with QBANK-03 metadata
    - mcq_options: Multiple choice options (child table)
    - matching_pairs: Matching question pairs (child table)

    Also creates all indexes per D-02.
    """
    logger.info("Migration #1: Creating initial Question Bank schema")

    # Execute each schema statement in order
    # SCHEMA_STATEMENTS is ordered: tables → indexes → inserts
    for statement in SCHEMA_STATEMENTS:
        try:
            await db.execute(statement)
        except Exception as e:
            # Log but don't fail - IF NOT EXISTS should handle duplicates
            logger.debug(f"Migration statement note: {e}")

    await db.commit()
    logger.info("Migration #1: Initial schema created successfully")


# ── Migration Registry ────────────────────────────────────────────────


async def _migration_002_add_language_column(db: aiosqlite.Connection) -> None:
    """Migration #2: Add language column to questions table.

    Adds 'language' column (TEXT, DEFAULT 'ru') so questions can be
    filtered by the course language when assembling tests.
    Existing questions default to 'ru' (safe fallback).
    """
    logger.info("Migration #2: Adding language column to questions table")
    try:
        await db.execute("""
            ALTER TABLE questions ADD COLUMN language TEXT NOT NULL DEFAULT 'ru'
        """)
        await db.commit()
        logger.info("Migration #2: language column added")
    except Exception as e:
        # Column may already exist if migration ran partially
        logger.debug(f"Migration #2 note (column may already exist): {e}")

    # Add index for language filtering
    try:
        await db.execute("""
            CREATE INDEX IF NOT EXISTS idx_questions_module_lang
            ON questions(module_id, language)
        """)
        await db.commit()
        logger.info("Migration #2: index on (module_id, language) created")
    except Exception as e:
        logger.debug(f"Migration #2 index note: {e}")


# Ordered list of migrations: (version, name, async_function)
MIGRATIONS: list[tuple[int, str, MigrationFunc]] = [
    (1, "initial_schema", _migration_001_initial_schema),
    (2, "add_language_column", _migration_002_add_language_column),
]


async def run_migrations(db: aiosqlite.Connection) -> None:
    """Apply all pending migrations in order.

    This function:
        1. Creates/ensures schema_version table exists
        2. Gets current version
        3. Runs all migrations with version > current_version
        4. Updates version after each successful migration
        5. Logs progress and handles errors gracefully

    Args:
        db: Database connection.

    Note:
        Migration failures are logged but not raised to prevent
        the application from crashing on startup. The error should be
        addressed before the next deployment.
    """
    try:
        # Ensure version tracking table exists
        await _ensure_schema_version_table(db)

        # Get current schema version
        current_version = await _get_current_version(db)
        logger.info(f"Current Question Bank schema version: {current_version}")

        # Find and run pending migrations
        pending = [(v, n, f) for v, n, f in MIGRATIONS if v > current_version]

        if not pending:
            logger.debug("No pending Question Bank migrations to apply")
            return

        logger.info(f"Applying {len(pending)} Question Bank migration(s)...")

        for version, name, migration_func in pending:
            try:
                logger.info(f"Running migration #{version}: {name}")
                await migration_func(db)
                await _set_version(db, version)
                logger.info(f"Migration #{version} completed successfully")
            except Exception as e:
                logger.error(f"Migration #{version} ({name}) failed: {e}")
                # Log but don't raise - prevent crash on startup
                # Migration issue should be fixed in next deployment
                break

    except Exception as e:
        logger.error(f"Migration runner failed: {e}")
        # Log but don't raise - allow startup even if migrations fail
