"""Tests for bot database layer."""

import asyncio
import os
import tempfile

import pytest
import pytest_asyncio

from scorm_agents.bot.db import (
    create_course,
    create_job,
    get_conversation,
    get_free_runs_used,
    get_or_create_user,
    get_recent_jobs,
    get_usage_stats,
    get_user,
    get_user_courses,
    increment_free_runs_used,
    init_db,
    list_all_users,
    reset_free_runs,
    save_message,
    update_course_status,
    update_job_status,
    update_user_phone,
)


@pytest_asyncio.fixture
async def db():
    """Provide a temporary database connection."""
    with tempfile.TemporaryDirectory() as d:
        conn = await init_db(os.path.join(d, "test.db"))
        yield conn
        await conn.close()


@pytest.mark.asyncio
async def test_init_db_creates_tables(db):
    """init_db should create users, courses, conversations tables."""
    cursor = await db.execute(
        "SELECT name FROM sqlite_master WHERE type='table' ORDER BY name"
    )
    tables = [row[0] for row in await cursor.fetchall()]
    assert "users" in tables
    assert "courses" in tables
    assert "conversations" in tables


@pytest.mark.asyncio
async def test_get_or_create_user_new(db):
    """First call creates a new user."""
    user = await get_or_create_user(db, 12345, "Alice")
    assert user.id == 12345
    assert user.full_name == "Alice"
    assert user.phone is None
    assert user.free_runs_used == 0


@pytest.mark.asyncio
async def test_get_or_create_user_existing(db):
    """Second call returns the same user."""
    await get_or_create_user(db, 12345, "Alice")
    same = await get_or_create_user(db, 12345, "Alice")
    assert same.id == 12345


@pytest.mark.asyncio
async def test_update_user_phone(db):
    """Phone update persists."""
    await get_or_create_user(db, 12345, "Alice")
    await update_user_phone(db, 12345, "+77001112233")
    user = await get_user(db, 12345)
    assert user.phone == "+77001112233"


@pytest.mark.asyncio
async def test_get_user_not_found(db):
    """Non-existent user returns None."""
    assert await get_user(db, 99999) is None


@pytest.mark.asyncio
async def test_create_and_list_courses(db):
    """Create a course and retrieve it."""
    await get_or_create_user(db, 1, "Bob")
    course = await create_course(db, 1, "Go Basics")
    assert course.status == "pending"
    assert course.title == "Go Basics"

    courses = await get_user_courses(db, 1)
    assert len(courses) == 1
    assert courses[0].id == course.id


@pytest.mark.asyncio
async def test_free_runs_counting(db):
    """free_runs_used counter reflects increments and resets."""
    await get_or_create_user(db, 1, "Bob")
    assert await get_free_runs_used(db, 1) == 0

    await increment_free_runs_used(db, 1)
    assert await get_free_runs_used(db, 1) == 1

    await increment_free_runs_used(db, 1)
    assert await get_free_runs_used(db, 1) == 2

    # Admin reset should bring it back to 0
    await reset_free_runs(db, 1)
    assert await get_free_runs_used(db, 1) == 0


@pytest.mark.asyncio
async def test_conversation_save_and_retrieve(db):
    """Messages are saved and retrieved in chronological order."""
    await get_or_create_user(db, 1, "Bob")
    await save_message(db, 1, "user", "Hello")
    await save_message(db, 1, "assistant", "Hi!")

    msgs = await get_conversation(db, 1)
    assert len(msgs) == 2
    assert msgs[0].role == "user"
    assert msgs[1].content == "Hi!"


@pytest.mark.asyncio
async def test_list_all_users(db):
    """list_all_users returns all users ordered by registration date."""
    await get_or_create_user(db, 1, "Alice")
    await get_or_create_user(db, 2, "Bob")
    await get_or_create_user(db, 3, "Carol")
    users = await list_all_users(db)
    assert len(users) == 3
    # Newest first
    assert users[0].full_name == "Carol"
    assert users[-1].full_name == "Alice"


@pytest.mark.asyncio
async def test_get_usage_stats(db):
    """get_usage_stats returns correct aggregate counts."""
    await get_or_create_user(db, 1, "Alice")
    await get_or_create_user(db, 2, "Bob")
    await create_course(db, 1, "Course A")
    job1 = await create_job(db, 1, "/tmp/docs", "Job 1")
    await update_job_status(db, job1.id, "completed",
                            started_at="2026-01-01T00:00:00",
                            completed_at="2026-01-01T00:05:00")
    job2 = await create_job(db, 2, "/tmp/docs2", "Job 2")
    await update_job_status(db, job2.id, "failed",
                            error_message="boom")

    stats = await get_usage_stats(db)
    assert stats["total_users"] == 2
    assert stats["total_courses"] == 1
    assert stats["total_jobs"] == 2
    assert stats["completed_jobs"] == 1
    assert stats["failed_jobs"] == 1
    assert stats["avg_completion_time_seconds"] == 300.0


@pytest.mark.asyncio
async def test_get_recent_jobs(db):
    """get_recent_jobs returns jobs newest first with limit."""
    await get_or_create_user(db, 1, "Alice")
    for i in range(5):
        await create_job(db, 1, f"/tmp/d{i}", f"Job {i}")
    jobs = await get_recent_jobs(db, limit=3)
    assert len(jobs) == 3
    assert jobs[0].title == "Job 4"  # newest first
    assert jobs[-1].title == "Job 2"


@pytest.mark.asyncio
async def test_reset_free_runs(db):
    """reset_free_runs sets free_runs_used back to 0."""
    await get_or_create_user(db, 1, "Alice")
    await increment_free_runs_used(db, 1)
    await increment_free_runs_used(db, 1)
    user = await get_user(db, 1)
    assert user.free_runs_used == 2

    await reset_free_runs(db, 1)
    user = await get_user(db, 1)
    assert user.free_runs_used == 0
