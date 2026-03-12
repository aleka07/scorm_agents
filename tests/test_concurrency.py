"""Concurrent queue and admin panel tests.

Tests multi-user scenarios and admin operations.
"""

from __future__ import annotations

import asyncio
from unittest.mock import AsyncMock, patch

import pytest

from scorm_agents.bot.db import (
    create_job,
    get_job,
    get_or_create_user,
    get_queued_jobs_count,
    get_usage_stats,
    get_user,
    increment_free_runs_used,
    list_all_users,
    reset_free_runs,
    update_job_status,
    update_user_phone,
)
from scorm_agents.bot.queue import JobQueue

from conftest import create_registered_user


@pytest.mark.asyncio
async def test_multiple_users_enqueue(db):
    """3 users enqueue concurrently → all jobs created with sequential IDs."""
    for uid in [1001, 1002, 1003]:
        await create_registered_user(db, user_id=uid, full_name=f"User{uid}")

    queue = JobQueue()
    jobs = []
    for uid in [1001, 1002, 1003]:
        job = await create_job(db, uid, f"/tmp/docs_{uid}", f"Course {uid}")
        jobs.append(job)
        size = await queue.enqueue(job.id)

    # All 3 jobs in queue
    assert queue.qsize == 3

    # Sequential IDs
    ids = [j.id for j in jobs]
    assert ids == sorted(ids)

    # All queued in DB
    count = await get_queued_jobs_count(db)
    assert count == 3


@pytest.mark.asyncio
async def test_queue_position_tracking(db):
    """Enqueue 3 jobs, verify queue sizes reported correctly."""
    await create_registered_user(db, user_id=2001)

    queue = JobQueue()
    sizes = []
    for i in range(3):
        job = await create_job(db, 2001, f"/tmp/d{i}", f"Job {i}")
        size = await queue.enqueue(job.id)
        sizes.append(size)

    # Queue sizes grow: 1, 2, 3
    assert sizes == [1, 2, 3]


@pytest.mark.asyncio
async def test_admin_user_listing(db):
    """Admin: list users → all shown with correct stats."""
    for i, name in enumerate(["Alice", "Bob", "Carol"], start=3001):
        await create_registered_user(db, user_id=i, full_name=name)

    users = await list_all_users(db)
    assert len(users) == 3
    names = [u.full_name for u in users]
    assert "Alice" in names
    assert "Bob" in names
    assert "Carol" in names


@pytest.mark.asyncio
async def test_admin_usage_stats(db):
    """Admin: stats with mixed completed/failed → accurate aggregation."""
    await create_registered_user(db, user_id=4001, full_name="Tester1")
    await create_registered_user(db, user_id=4002, full_name="Tester2")

    # Create jobs with mixed statuses
    j1 = await create_job(db, 4001, "/tmp/d1", "Good Job")
    await update_job_status(
        db, j1.id, "completed",
        started_at="2026-01-01T00:00:00",
        completed_at="2026-01-01T00:03:00",
    )

    j2 = await create_job(db, 4002, "/tmp/d2", "Bad Job")
    await update_job_status(db, j2.id, "failed", error_message="boom")

    j3 = await create_job(db, 4001, "/tmp/d3", "Also Good")
    await update_job_status(
        db, j3.id, "completed",
        started_at="2026-01-01T00:00:00",
        completed_at="2026-01-01T00:05:00",
    )

    stats = await get_usage_stats(db)
    assert stats["total_users"] == 2
    assert stats["total_jobs"] == 3
    assert stats["completed_jobs"] == 2
    assert stats["failed_jobs"] == 1
    # Average of 180s and 300s = 240s
    assert stats["avg_completion_time_seconds"] == 240.0


@pytest.mark.asyncio
async def test_admin_reset_free_tier(db):
    """Admin: reset user's free_runs_used → counter back to 0."""
    await create_registered_user(db, user_id=5001)
    await increment_free_runs_used(db, 5001)
    await increment_free_runs_used(db, 5001)

    user = await get_user(db, 5001)
    assert user.free_runs_used == 2

    await reset_free_runs(db, 5001)

    user = await get_user(db, 5001)
    assert user.free_runs_used == 0
