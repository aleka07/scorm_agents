"""SQLite migration system for the Telegram bot database.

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
        (1, "add_language_column", _add_language_column),
        (2, "add_user_preference", _add_user_preference),
    ]
"""

from __future__ import annotations

import logging
from typing import Callable, Coroutine

import aiosqlite

logger = logging.getLogger(__name__)

# Type alias for migration functions
MigrationFunc = Callable[[aiosqlite.Connection], Coroutine[None, None, None]]


async def _ensure_schema_version_table(db: aiosqlite.Connection) -> None:
    """Create the schema_version tracking table if it doesn't exist."""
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


async def _migration_001_add_language_column(db: aiosqlite.Connection) -> None:
    """Migration #1: Add language column to syllabus_config table.

    This migration adds a 'language' column with default value 'ru'
    to support Russian and Kazakh language selection.
    """
    # Check if column already exists (idempotent)
    cursor = await db.execute(
        "SELECT name FROM pragma_table_info('syllabus_config') WHERE name='language'"
    )
    if await cursor.fetchone():
        logger.info("Migration #1: language column already exists, skipping")
        return

    # Add the column with default value 'ru'
    await db.execute(
        "ALTER TABLE syllabus_config ADD COLUMN language TEXT NOT NULL DEFAULT 'ru'"
    )
    await db.commit()
    logger.info("Migration #1: Added language column to syllabus_config")


async def _migration_002_add_guidance_columns(db: aiosqlite.Connection) -> None:
    """Migration #2: Add guidance-related columns to jobs table.

    This migration adds four columns to support the user guidance workflow:
    - user_guidance: Raw guidance text from user
    - proposed_structure: JSON string of CourseStructure from Architect Agent
    - structure_approved: Boolean flag for approval status
    - structure_iteration: Counter for modification rounds
    """
    # Check and add user_guidance column (idempotent)
    cursor = await db.execute(
        "SELECT name FROM pragma_table_info('jobs') WHERE name='user_guidance'"
    )
    if await cursor.fetchone():
        logger.info("Migration #2: user_guidance column already exists, skipping")
    else:
        await db.execute("ALTER TABLE jobs ADD COLUMN user_guidance TEXT")
        await db.commit()
        logger.info("Migration #2: Added user_guidance column to jobs")

    # Check and add proposed_structure column (idempotent)
    cursor = await db.execute(
        "SELECT name FROM pragma_table_info('jobs') WHERE name='proposed_structure'"
    )
    if await cursor.fetchone():
        logger.info("Migration #2: proposed_structure column already exists, skipping")
    else:
        await db.execute("ALTER TABLE jobs ADD COLUMN proposed_structure TEXT")
        await db.commit()
        logger.info("Migration #2: Added proposed_structure column to jobs")

    # Check and add structure_approved column (idempotent)
    cursor = await db.execute(
        "SELECT name FROM pragma_table_info('jobs') WHERE name='structure_approved'"
    )
    if await cursor.fetchone():
        logger.info("Migration #2: structure_approved column already exists, skipping")
    else:
        await db.execute(
            "ALTER TABLE jobs ADD COLUMN structure_approved BOOLEAN NOT NULL DEFAULT 0"
        )
        await db.commit()
        logger.info("Migration #2: Added structure_approved column to jobs")

    # Check and add structure_iteration column (idempotent)
    cursor = await db.execute(
        "SELECT name FROM pragma_table_info('jobs') WHERE name='structure_iteration'"
    )
    if await cursor.fetchone():
        logger.info("Migration #2: structure_iteration column already exists, skipping")
    else:
        await db.execute(
            "ALTER TABLE jobs ADD COLUMN structure_iteration INTEGER NOT NULL DEFAULT 0"
        )
        await db.commit()
        logger.info("Migration #2: Added structure_iteration column to jobs")


async def _migration_003_add_setup_message_id(db: aiosqlite.Connection) -> None:
    """Migration #3: Add setup_message_id column to jobs table.

    Stores the Telegram message_id of the setup/progress message so
    the pipeline can reuse it for the single-evolving-message UX.
    """
    cursor = await db.execute(
        "SELECT name FROM pragma_table_info('jobs') WHERE name='setup_message_id'"
    )
    if await cursor.fetchone():
        logger.info("Migration #3: setup_message_id column already exists, skipping")
        return

    await db.execute("ALTER TABLE jobs ADD COLUMN setup_message_id INTEGER")
    await db.commit()
    logger.info("Migration #3: Added setup_message_id column to jobs")


# ── Migration Registry ────────────────────────────────────────────────


# Ordered list of migrations: (version, name, async_function)
MIGRATIONS: list[tuple[int, str, MigrationFunc]] = [
    (1, "add_language_column", _migration_001_add_language_column),
    (2, "add_guidance_columns", _migration_002_add_guidance_columns),
    (3, "add_setup_message_id", _migration_003_add_setup_message_id),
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
        the bot from crashing on startup. The error should be
        addressed before the next deployment.
    """
    try:
        # Ensure version tracking table exists
        await _ensure_schema_version_table(db)

        # Get current schema version
        current_version = await _get_current_version(db)
        logger.info(f"Current schema version: {current_version}")

        # Find and run pending migrations
        pending = [(v, n, f) for v, n, f in MIGRATIONS if v > current_version]

        if not pending:
            logger.debug("No pending migrations to apply")
            return

        logger.info(f"Applying {len(pending)} migration(s)...")

        for version, name, migration_func in pending:
            try:
                logger.info(f"Running migration #{version}: {name}")
                await migration_func(db)
                await _set_version(db, version)
                logger.info(f"Migration #{version} completed successfully")
            except Exception as e:
                logger.error(f"Migration #{version} ({name}) failed: {e}")
                # Log but don't raise - prevent bot crash on startup
                # Migration issue should be fixed in next deployment
                break

    except Exception as e:
        logger.error(f"Migration runner failed: {e}")
        # Log but don't raise - allow bot to start even if migrations fail
        # This prevents a broken migration from taking the bot offline


__all__ = ["run_migrations", "MIGRATIONS"]
