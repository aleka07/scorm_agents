"""Async SQLite database layer for the Telegram bot."""

from __future__ import annotations

import os
from datetime import datetime, timezone

import aiosqlite

from scorm_agents.bot.models import (
    Conversation,
    Course,
    Job,
    PendingUpload,
    SyllabusConfig,
    User,
)

from scorm_agents.bot.migrations import run_migrations

_SCHEMA = """
CREATE TABLE IF NOT EXISTS users (
    id            INTEGER PRIMARY KEY,   -- Telegram user_id
    phone         TEXT,
    full_name     TEXT NOT NULL,
    language_code TEXT,
    registered_at TEXT NOT NULL,
    free_runs_used INTEGER NOT NULL DEFAULT 0
);

CREATE TABLE IF NOT EXISTS courses (
    id           INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id      INTEGER NOT NULL REFERENCES users(id),
    title        TEXT NOT NULL,
    status       TEXT NOT NULL DEFAULT 'pending',
    created_at   TEXT NOT NULL,
    completed_at TEXT,
    zip_path     TEXT
);

CREATE TABLE IF NOT EXISTS conversations (
    id        INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id   INTEGER NOT NULL REFERENCES users(id),
    role      TEXT NOT NULL,
    content   TEXT NOT NULL,
    created_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS jobs (
    id            INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id       INTEGER NOT NULL REFERENCES users(id),
    status        TEXT NOT NULL DEFAULT 'queued',
    docs_dir      TEXT NOT NULL,
    title         TEXT,
    zip_path      TEXT,
    error_message TEXT,
    created_at    TEXT NOT NULL,
    started_at    TEXT,
    completed_at  TEXT
);

CREATE TABLE IF NOT EXISTS pending_uploads (
    id          INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id     INTEGER NOT NULL REFERENCES users(id),
    file_name   TEXT NOT NULL,
    file_path   TEXT NOT NULL,
    uploaded_at TEXT NOT NULL
);

CREATE INDEX IF NOT EXISTS idx_courses_user ON courses(user_id);
CREATE INDEX IF NOT EXISTS idx_conversations_user ON conversations(user_id, created_at);
CREATE INDEX IF NOT EXISTS idx_jobs_user ON jobs(user_id);
CREATE INDEX IF NOT EXISTS idx_jobs_status ON jobs(status);
CREATE TABLE IF NOT EXISTS syllabus_config (
    id           INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id      INTEGER NOT NULL REFERENCES users(id),
    course_hours REAL NOT NULL DEFAULT 2.0,
    num_sections INTEGER NOT NULL DEFAULT 3,
    language     TEXT NOT NULL DEFAULT 'en',
    created_at   TEXT NOT NULL,
    UNIQUE(user_id)
);

CREATE INDEX IF NOT EXISTS idx_pending_uploads_user ON pending_uploads(user_id);
"""


def _now_iso() -> str:
    return datetime.now(timezone.utc).isoformat()


async def init_db(db_path: str) -> aiosqlite.Connection:
    """Open (or create) the database and ensure schema exists.

    WAL mode is enabled for concurrent reads.
    Migrations are applied automatically to handle schema updates.
    """
    os.makedirs(os.path.dirname(db_path) or ".", exist_ok=True)
    db = await aiosqlite.connect(db_path)
    db.row_factory = aiosqlite.Row
    await db.execute("PRAGMA journal_mode=WAL")
    await db.executescript(_SCHEMA)
    await db.commit()
    await run_migrations(db)  # Apply any pending schema migrations
    return db


# ── Users ────────────────────────────────────────────────────────────


async def get_or_create_user(
    db: aiosqlite.Connection,
    telegram_id: int,
    full_name: str,
    phone: str | None = None,
) -> User:
    """Return existing user or create a new one."""
    row = await _fetch_user_row(db, telegram_id)
    if row:
        return _row_to_user(row)

    now = _now_iso()
    await db.execute(
        "INSERT INTO users (id, phone, full_name, registered_at) VALUES (?, ?, ?, ?)",
        (telegram_id, phone, full_name, now),
    )
    await db.commit()
    return User(
        id=telegram_id,
        phone=phone,
        full_name=full_name,
        registered_at=datetime.fromisoformat(now),
    )


async def update_user_phone(
    db: aiosqlite.Connection, telegram_id: int, phone: str
) -> None:
    """Set the phone number for a user."""
    await db.execute(
        "UPDATE users SET phone = ? WHERE id = ?",
        (phone, telegram_id),
    )
    await db.commit()


async def get_user(db: aiosqlite.Connection, telegram_id: int) -> User | None:
    """Fetch a user by Telegram ID, or None."""
    row = await _fetch_user_row(db, telegram_id)
    return _row_to_user(row) if row else None


# ── Courses ──────────────────────────────────────────────────────────


async def create_course(db: aiosqlite.Connection, user_id: int, title: str) -> Course:
    """Create a new course record and return it."""
    now = _now_iso()
    cursor = await db.execute(
        "INSERT INTO courses (user_id, title, status, created_at) VALUES (?, ?, 'pending', ?)",
        (user_id, title, now),
    )
    await db.commit()
    return Course(
        id=cursor.lastrowid,  # type: ignore[arg-type]
        user_id=user_id,
        title=title,
        status="pending",
        created_at=datetime.fromisoformat(now),
    )


async def update_course_status(
    db: aiosqlite.Connection,
    course_id: int,
    status: str,
    zip_path: str | None = None,
) -> None:
    """Update course status and optionally the zip_path."""
    completed_at = _now_iso() if status == "completed" else None
    await db.execute(
        "UPDATE courses SET status = ?, completed_at = ?, zip_path = ? WHERE id = ?",
        (status, completed_at, zip_path, course_id),
    )
    await db.commit()


async def get_user_courses(db: aiosqlite.Connection, user_id: int) -> list[Course]:
    """Return all courses for a user, newest first."""
    cursor = await db.execute(
        "SELECT * FROM courses WHERE user_id = ? ORDER BY created_at DESC",
        (user_id,),
    )
    rows = await cursor.fetchall()
    return [_row_to_course(r) for r in rows]


async def get_free_runs_used(db: aiosqlite.Connection, user_id: int) -> int:
    """Read the free_runs_used counter from the users table.

    This counter is incremented by increment_free_runs_used() on successful
    generation and reset to 0 by reset_free_runs() from the admin panel.
    """
    cursor = await db.execute(
        "SELECT free_runs_used FROM users WHERE id = ?",
        (user_id,),
    )
    row = await cursor.fetchone()
    return row[0] if row else 0


async def increment_free_runs_used(db: aiosqlite.Connection, user_id: int) -> None:
    """Atomically increment the free_runs_used counter on the users table."""
    await db.execute(
        "UPDATE users SET free_runs_used = free_runs_used + 1 WHERE id = ?",
        (user_id,),
    )
    await db.commit()


async def reset_free_runs(db: aiosqlite.Connection, user_id: int) -> None:
    """Reset free_runs_used to 0 for a user."""
    await db.execute("UPDATE users SET free_runs_used = 0 WHERE id = ?", (user_id,))
    await db.commit()


# ── Jobs ─────────────────────────────────────────────────────────────


async def create_job(
    db: aiosqlite.Connection, user_id: int, docs_dir: str, title: str | None = None
) -> Job:
    """Create a new job record and return it."""
    now = _now_iso()
    cursor = await db.execute(
        "INSERT INTO jobs (user_id, docs_dir, title, status, created_at) VALUES (?, ?, ?, 'queued', ?)",
        (user_id, docs_dir, title, now),
    )
    await db.commit()
    return Job(
        id=cursor.lastrowid,  # type: ignore[arg-type]
        user_id=user_id,
        docs_dir=docs_dir,
        title=title,
        status="queued",
        created_at=datetime.fromisoformat(now),
    )


async def update_job_status(
    db: aiosqlite.Connection,
    job_id: int,
    status: str,
    **kwargs: str | None,
) -> None:
    """Update job status and optional fields (zip_path, error_message, started_at, completed_at)."""
    sets = ["status = ?"]
    params: list[str | None] = [status]
    for col in ("zip_path", "error_message", "started_at", "completed_at", "title"):
        if col in kwargs:
            sets.append(f"{col} = ?")
            params.append(kwargs[col])
    params.append(str(job_id))  # type: ignore[arg-type]
    await db.execute(
        f"UPDATE jobs SET {', '.join(sets)} WHERE id = ?",
        params,
    )
    await db.commit()


async def get_job(db: aiosqlite.Connection, job_id: int) -> Job | None:
    """Fetch a job by ID, or None."""
    cursor = await db.execute("SELECT * FROM jobs WHERE id = ?", (job_id,))
    row = await cursor.fetchone()
    return _row_to_job(row) if row else None


async def get_user_jobs(db: aiosqlite.Connection, user_id: int) -> list[Job]:
    """Return all jobs for a user, newest first."""
    cursor = await db.execute(
        "SELECT * FROM jobs WHERE user_id = ? ORDER BY created_at DESC",
        (user_id,),
    )
    rows = await cursor.fetchall()
    return [_row_to_job(r) for r in rows]


async def get_queued_jobs_count(db: aiosqlite.Connection) -> int:
    """Count jobs with status='queued' or status='processing'."""
    cursor = await db.execute(
        "SELECT COUNT(*) FROM jobs WHERE status IN ('queued', 'processing')"
    )
    row = await cursor.fetchone()
    return row[0] if row else 0


async def get_user_active_jobs(db: aiosqlite.Connection, user_id: int) -> list[Job]:
    """Return active (queued or processing) jobs for a user."""
    async with db.execute(
        "SELECT * FROM jobs WHERE user_id = ? AND status IN ('queued', 'processing') "
        "ORDER BY created_at DESC",
        (user_id,),
    ) as cur:
        rows = await cur.fetchall()
        return [_row_to_job(r) for r in rows]


async def cleanup_stale_jobs(
    db: aiosqlite.Connection, max_age_hours: float = 2.0
) -> int:
    """Mark stale active jobs as failed.

    Jobs that have been in 'queued' or 'processing' state for longer than
    max_age_hours are auto-marked as 'failed' to prevent permanently blocking
    new course generation.

    Args:
        db: Database connection.
        max_age_hours: Maximum age in hours before a job is considered stale.

    Returns:
        Number of stale jobs cleaned up.
    """
    cutoff = datetime.now(timezone.utc).isoformat()
    # Calculate cutoff time (current time minus max_age_hours)
    from datetime import timedelta

    cutoff_dt = datetime.now(timezone.utc) - timedelta(hours=max_age_hours)
    cutoff = cutoff_dt.isoformat()

    now = datetime.now(timezone.utc).isoformat()
    result = await db.execute(
        """
        UPDATE jobs
        SET status = 'failed',
            error_message = 'Auto-cleanup: job was stuck for over ' || ? || ' hours',
            completed_at = ?
        WHERE status IN ('queued', 'processing')
          AND created_at < ?
        """,
        (str(max_age_hours), now, cutoff),
    )
    await db.commit()
    return result.rowcount


# ── Job Guidance Functions ──────────────────────────────────────────


async def update_job_proposed_structure(
    db: aiosqlite.Connection,
    job_id: int,
    proposed_structure: str | None = None,
    structure_approved: bool | None = None,
    structure_iteration: int | None = None,
    user_guidance: str | None = None,
) -> None:
    """Update guidance-related fields for a job.

    Updates any combination of the guidance fields. Only fields that are
    provided (not None) will be updated.

    Args:
        db: Database connection
        job_id: The job ID to update
        proposed_structure: JSON string of CourseStructure from Architect Agent
        structure_approved: Boolean flag indicating user approval
        structure_iteration: Modification round counter (0-3)
        user_guidance: Raw guidance text from user
    """
    sets: list[str] = []
    params: list[str | int | bool | None] = []

    if proposed_structure is not None:
        sets.append("proposed_structure = ?")
        params.append(proposed_structure)
    if structure_approved is not None:
        sets.append("structure_approved = ?")
        params.append(structure_approved)
    if structure_iteration is not None:
        sets.append("structure_iteration = ?")
        params.append(structure_iteration)
    if user_guidance is not None:
        sets.append("user_guidance = ?")
        params.append(user_guidance)

    if not sets:
        return  # Nothing to update

    params.append(job_id)
    await db.execute(
        f"UPDATE jobs SET {', '.join(sets)} WHERE id = ?",
        params,
    )
    await db.commit()


async def get_job_proposed_structure(
    db: aiosqlite.Connection, job_id: int
) -> tuple[str | None, bool, int, str | None] | None:
    """Fetch proposed structure and guidance fields for a job.

    Args:
        db: Database connection
        job_id: The job ID to fetch

    Returns:
        Tuple of (proposed_structure, is_approved, iteration_count, user_guidance)
        or None if job not found.
    """
    cursor = await db.execute(
        "SELECT proposed_structure, structure_approved, structure_iteration, "
        "user_guidance FROM jobs WHERE id = ?",
        (job_id,),
    )
    row = await cursor.fetchone()
    if not row:
        return None
    return (
        row["proposed_structure"],
        bool(row["structure_approved"]),
        row["structure_iteration"],
        row["user_guidance"],
    )


# ── Job Setup Message Tracking ──────────────────────────────────────


async def update_job_setup_message_id(
    db: aiosqlite.Connection,
    job_id: int,
    message_id: int,
) -> None:
    """Store the Telegram message_id used for setup/progress display."""
    await db.execute(
        "UPDATE jobs SET setup_message_id = ? WHERE id = ?",
        (message_id, job_id),
    )
    await db.commit()


# ── Admin queries ────────────────────────────────────────────────────


async def list_all_users(db: aiosqlite.Connection) -> list[User]:
    """Return all users ordered by registered_at descending."""
    cursor = await db.execute("SELECT * FROM users ORDER BY registered_at DESC")
    rows = await cursor.fetchall()
    return [_row_to_user(r) for r in rows]


async def get_usage_stats(db: aiosqlite.Connection) -> dict:
    """Return aggregate usage statistics.

    Keys: total_users, total_courses, total_jobs, completed_jobs,
          failed_jobs, avg_completion_time_seconds.
    """
    stats: dict = {}

    cursor = await db.execute("SELECT COUNT(*) FROM users")
    stats["total_users"] = (await cursor.fetchone())[0]

    cursor = await db.execute("SELECT COUNT(*) FROM courses")
    stats["total_courses"] = (await cursor.fetchone())[0]

    cursor = await db.execute("SELECT COUNT(*) FROM jobs")
    stats["total_jobs"] = (await cursor.fetchone())[0]

    cursor = await db.execute("SELECT COUNT(*) FROM jobs WHERE status = 'completed'")
    stats["completed_jobs"] = (await cursor.fetchone())[0]

    cursor = await db.execute("SELECT COUNT(*) FROM jobs WHERE status = 'failed'")
    stats["failed_jobs"] = (await cursor.fetchone())[0]

    cursor = await db.execute(
        "SELECT AVG("
        "  (julianday(completed_at) - julianday(started_at)) * 86400"
        ") FROM jobs WHERE status = 'completed' AND started_at IS NOT NULL"
    )
    row = await cursor.fetchone()
    stats["avg_completion_time_seconds"] = round(row[0], 1) if row[0] else 0.0

    return stats


async def get_recent_jobs(db: aiosqlite.Connection, limit: int = 20) -> list[Job]:
    """Return recent jobs across all users, newest first."""
    cursor = await db.execute(
        "SELECT * FROM jobs ORDER BY created_at DESC LIMIT ?",
        (limit,),
    )
    rows = await cursor.fetchall()
    return [_row_to_job(r) for r in rows]


async def get_all_active_jobs(db: aiosqlite.Connection) -> list[Job]:
    """Return all queued/processing jobs, ordered by created_at ASC (queue order)."""
    cursor = await db.execute(
        "SELECT * FROM jobs WHERE status IN ('queued', 'processing') ORDER BY created_at ASC"
    )
    rows = await cursor.fetchall()
    return [_row_to_job(r) for r in rows]


async def get_job_with_user(
    db: aiosqlite.Connection, job_id: int
) -> tuple[Job, User] | None:
    """Fetch a job and its owner in a single query. Returns (Job, User) or None."""
    cursor = await db.execute(
        "SELECT j.*, u.phone, u.full_name, u.language_code, u.registered_at, u.free_runs_used "
        "FROM jobs j JOIN users u ON j.user_id = u.id WHERE j.id = ?",
        (job_id,),
    )
    row = await cursor.fetchone()
    if not row:
        return None
    job = _row_to_job(row)
    user = User(
        id=row["user_id"],
        phone=row["phone"],
        full_name=row["full_name"],
        language_code=row["language_code"],
        registered_at=datetime.fromisoformat(row["registered_at"]),
        free_runs_used=row["free_runs_used"],
    )
    return (job, user)


async def get_failed_jobs(db: aiosqlite.Connection, limit: int = 10) -> list[Job]:
    """Return recent failed jobs, newest first. Restart candidates."""
    cursor = await db.execute(
        "SELECT * FROM jobs WHERE status = 'failed' ORDER BY completed_at DESC LIMIT ?",
        (limit,),
    )
    rows = await cursor.fetchall()
    return [_row_to_job(r) for r in rows]


# ── Conversations ────────────────────────────────────────────────────


async def save_message(
    db: aiosqlite.Connection, user_id: int, role: str, content: str
) -> None:
    """Persist a single conversation message."""
    await db.execute(
        "INSERT INTO conversations (user_id, role, content, created_at) VALUES (?, ?, ?, ?)",
        (user_id, role, content, _now_iso()),
    )
    await db.commit()


async def get_conversation(
    db: aiosqlite.Connection, user_id: int, limit: int = 50
) -> list[Conversation]:
    """Retrieve recent conversation messages for a user."""
    cursor = await db.execute(
        "SELECT * FROM conversations WHERE user_id = ? ORDER BY created_at DESC LIMIT ?",
        (user_id, limit),
    )
    rows = await cursor.fetchall()
    return [_row_to_conversation(r) for r in reversed(rows)]  # chronological


# ── Pending Uploads ──────────────────────────────────────────────────


async def add_pending_upload(
    db: aiosqlite.Connection,
    user_id: int,
    file_name: str,
    file_path: str,
) -> PendingUpload:
    """Persist an uploaded file for the user."""
    now = _now_iso()
    cursor = await db.execute(
        "INSERT INTO pending_uploads (user_id, file_name, file_path, uploaded_at) VALUES (?, ?, ?, ?)",
        (user_id, file_name, file_path, now),
    )
    await db.commit()
    return PendingUpload(
        id=cursor.lastrowid,  # type: ignore[arg-type]
        user_id=user_id,
        file_name=file_name,
        file_path=file_path,
        uploaded_at=datetime.fromisoformat(now),
    )


async def get_pending_uploads(
    db: aiosqlite.Connection, user_id: int
) -> list[PendingUpload]:
    """Return all pending uploads for a user, oldest first."""
    cursor = await db.execute(
        "SELECT * FROM pending_uploads WHERE user_id = ? ORDER BY uploaded_at ASC",
        (user_id,),
    )
    rows = await cursor.fetchall()
    return [_row_to_pending_upload(r) for r in rows]


async def delete_pending_upload(
    db: aiosqlite.Connection, upload_id: int, user_id: int
) -> bool:
    """Delete a pending upload by ID (ownership-checked). Returns True if deleted."""
    cursor = await db.execute(
        "DELETE FROM pending_uploads WHERE id = ? AND user_id = ?",
        (upload_id, user_id),
    )
    await db.commit()
    return cursor.rowcount > 0


async def clear_pending_uploads(db: aiosqlite.Connection, user_id: int) -> None:
    """Remove ALL pending uploads for a user (after job creation)."""
    await db.execute("DELETE FROM pending_uploads WHERE user_id = ?", (user_id,))
    await db.commit()


# ── Syllabus Config ──────────────────────────────────────────────────


async def upsert_syllabus_config(
    db: aiosqlite.Connection,
    user_id: int,
    course_hours: float,
    num_sections: int,
) -> SyllabusConfig:
    """Create or update the syllabus config for a user (one pending config at a time)."""
    now = _now_iso()
    await db.execute(
        "INSERT INTO syllabus_config (user_id, course_hours, num_sections, created_at) "
        "VALUES (?, ?, ?, ?) "
        "ON CONFLICT(user_id) DO UPDATE SET "
        "course_hours = excluded.course_hours, "
        "num_sections = excluded.num_sections, "
        "created_at = excluded.created_at",
        (user_id, course_hours, num_sections, now),
    )
    await db.commit()
    # Fetch the row back to get the id
    cursor = await db.execute(
        "SELECT * FROM syllabus_config WHERE user_id = ?", (user_id,)
    )
    row = await cursor.fetchone()
    return _row_to_syllabus_config(row)  # type: ignore[arg-type]


async def get_syllabus_config(
    db: aiosqlite.Connection, user_id: int
) -> SyllabusConfig | None:
    """Fetch pending syllabus config for a user, or None."""
    cursor = await db.execute(
        "SELECT * FROM syllabus_config WHERE user_id = ?", (user_id,)
    )
    row = await cursor.fetchone()
    return _row_to_syllabus_config(row) if row else None


async def delete_syllabus_config(db: aiosqlite.Connection, user_id: int) -> None:
    """Delete the pending syllabus config for a user (cleanup after job creation)."""
    await db.execute("DELETE FROM syllabus_config WHERE user_id = ?", (user_id,))
    await db.commit()


# ── Language Config ─────────────────────────────────────────────────


async def upsert_language_config(
    db: aiosqlite.Connection,
    user_id: int,
    language: str,
) -> None:
    """Store or update user's interface language.

    Args:
        db: Database connection
        user_id: Telegram user ID
        language: Language code ('en', 'ru', or 'kk')
    """
    await db.execute(
        "UPDATE users SET language_code = ? WHERE id = ?",
        (language, user_id),
    )
    await db.commit()


async def upsert_course_language_config(
    db: aiosqlite.Connection,
    user_id: int,
    language: str,
) -> None:
    """Store or update the language for the pending course generation."""
    now = _now_iso()
    await db.execute(
        """INSERT INTO syllabus_config (user_id, course_hours, num_sections, language, created_at)
           VALUES (?, 2.0, 3, ?, ?)
           ON CONFLICT(user_id) DO UPDATE SET
               language = excluded.language,
               created_at = excluded.created_at""",
        (user_id, language, now),
    )
    await db.commit()


async def get_language_config(
    db: aiosqlite.Connection,
    user_id: int,
) -> str:
    """Get user's interface language, defaulting to 'en'.

    Args:
        db: Database connection
        user_id: Telegram user ID

    Returns:
        Language code ('en', 'ru', or 'kk'), defaults to 'en' if not set
    """
    cursor = await db.execute(
        "SELECT language_code FROM users WHERE id = ?",
        (user_id,),
    )
    row = await cursor.fetchone()
    if row and row[0]:
        return row[0]
    return "en"


async def _migrate_add_language_column(db: aiosqlite.Connection) -> None:
    """DEPRECATED: Use migration #1 in migrations.py instead.

    This function is kept for reference but should not be called directly.
    The migration system (migrations.py) now handles schema updates automatically.
    """
    cursor = await db.execute(
        "SELECT name FROM pragma_table_info('syllabus_config') WHERE name='language'"
    )
    if not await cursor.fetchone():
        await db.execute(
            "ALTER TABLE syllabus_config ADD COLUMN language TEXT NOT NULL DEFAULT 'en'"
        )
        await db.commit()


# ── Internal helpers ─────────────────────────────────────────────────


async def _fetch_user_row(
    db: aiosqlite.Connection, telegram_id: int
) -> aiosqlite.Row | None:
    cursor = await db.execute("SELECT * FROM users WHERE id = ?", (telegram_id,))
    return await cursor.fetchone()


def _row_to_user(row: aiosqlite.Row) -> User:
    return User(
        id=row["id"],
        phone=row["phone"],
        full_name=row["full_name"],
        language_code=row["language_code"],
        registered_at=datetime.fromisoformat(row["registered_at"]),
        free_runs_used=row["free_runs_used"],
    )


def _row_to_course(row: aiosqlite.Row) -> Course:
    return Course(
        id=row["id"],
        user_id=row["user_id"],
        title=row["title"],
        status=row["status"],
        created_at=datetime.fromisoformat(row["created_at"]),
        completed_at=datetime.fromisoformat(row["completed_at"])
        if row["completed_at"]
        else None,
        zip_path=row["zip_path"],
    )


def _row_to_conversation(row: aiosqlite.Row) -> Conversation:
    return Conversation(
        id=row["id"],
        user_id=row["user_id"],
        role=row["role"],
        content=row["content"],
        created_at=datetime.fromisoformat(row["created_at"]),
    )


def _row_to_job(row: aiosqlite.Row) -> Job:
    return Job(
        id=row["id"],
        user_id=row["user_id"],
        status=row["status"],
        docs_dir=row["docs_dir"],
        title=row["title"],
        zip_path=row["zip_path"],
        error_message=row["error_message"],
        created_at=datetime.fromisoformat(row["created_at"]),
        started_at=datetime.fromisoformat(row["started_at"])
        if row["started_at"]
        else None,
        completed_at=datetime.fromisoformat(row["completed_at"])
        if row["completed_at"]
        else None,
        user_guidance=row["user_guidance"] if "user_guidance" in row.keys() else None,
        proposed_structure=row["proposed_structure"]
        if "proposed_structure" in row.keys()
        else None,
        structure_approved=bool(row["structure_approved"])
        if "structure_approved" in row.keys()
        else False,
        structure_iteration=row["structure_iteration"]
        if "structure_iteration" in row.keys()
        else 0,
        setup_message_id=row["setup_message_id"]
        if "setup_message_id" in row.keys()
        else None,
    )


def _row_to_pending_upload(row: aiosqlite.Row) -> PendingUpload:
    return PendingUpload(
        id=row["id"],
        user_id=row["user_id"],
        file_name=row["file_name"],
        file_path=row["file_path"],
        uploaded_at=datetime.fromisoformat(row["uploaded_at"]),
    )


def _row_to_syllabus_config(row: aiosqlite.Row) -> SyllabusConfig:
    return SyllabusConfig(
        id=row["id"],
        user_id=row["user_id"],
        course_hours=row["course_hours"],
        num_sections=row["num_sections"],
        language=row["language"] if "language" in row.keys() else "en",
        created_at=datetime.fromisoformat(row["created_at"]),
    )
