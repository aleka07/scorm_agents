"""Tests for bot database layer."""

import asyncio
import os
import tempfile

import pytest
import pytest_asyncio

from scorm_agents.bot.db import (
    create_course,
    get_conversation,
    get_free_runs_used,
    get_or_create_user,
    get_user,
    get_user_courses,
    init_db,
    save_message,
    update_course_status,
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
    """Completed courses count as free runs used."""
    await get_or_create_user(db, 1, "Bob")
    c = await create_course(db, 1, "Test")
    assert await get_free_runs_used(db, 1) == 0

    await update_course_status(db, c.id, "completed", "/tmp/out.zip")
    assert await get_free_runs_used(db, 1) == 1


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
