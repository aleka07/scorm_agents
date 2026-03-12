"""Tests for Phase 9 — Admin Real-time Dashboard features.

Covers: JobTracker singleton, cooperative cancellation, new DB queries,
admin panel keyboard changes.
"""

from __future__ import annotations

import os
import tempfile
import time
from unittest.mock import MagicMock

import pytest
import pytest_asyncio

from scorm_agents.bot.db import (
    create_job,
    get_all_active_jobs,
    get_failed_jobs,
    get_job_with_user,
    get_or_create_user,
    init_db,
    update_job_status,
)
from scorm_agents.bot.job_tracker import JobTracker, JobTrackerEntry
from scorm_agents.bot.queue import JobQueue
from scorm_agents.progress import ProgressEvent, StageType


# ── Fixtures ──────────────────────────────────────────────────────────


@pytest_asyncio.fixture
async def db():
    """Provide an in-memory-on-disk temp database connection."""
    with tempfile.TemporaryDirectory() as d:
        conn = await init_db(os.path.join(d, "test.db"))
        yield conn
        await conn.close()


@pytest.fixture(autouse=True)
def _reset_job_tracker():
    """Reset the JobTracker singleton between tests."""
    JobTracker._instance = None
    yield
    JobTracker._instance = None


# ── JobTracker tests ──────────────────────────────────────────────────


def test_job_tracker_singleton():
    """JobTracker.get() returns the same instance on repeated calls."""
    a = JobTracker.get()
    b = JobTracker.get()
    assert a is b


def test_job_tracker_update_started():
    """Update with 'started' event sets current_stage."""
    tracker = JobTracker.get()
    event = ProgressEvent(
        stage=StageType.INGESTION, status="started", message="begin"
    )
    tracker.update(1, 100, event)

    entry = tracker.get_entry(1)
    assert entry is not None
    assert entry.current_stage == StageType.INGESTION
    assert entry.stage_started_at > 0


def test_job_tracker_update_completed():
    """Update with 'completed' event moves stage to stages_done."""
    tracker = JobTracker.get()
    tracker.update(1, 100, ProgressEvent(
        stage=StageType.INGESTION, status="started", message=""
    ))
    tracker.update(1, 100, ProgressEvent(
        stage=StageType.INGESTION, status="completed", message="done", elapsed=5.0
    ))

    entry = tracker.get_entry(1)
    assert entry.current_stage is None
    assert len(entry.stages_done) == 1
    assert entry.stages_done[0] == (StageType.INGESTION, 5.0)


def test_job_tracker_update_error():
    """Update with 'error' event sets error field."""
    tracker = JobTracker.get()
    tracker.update(1, 100, ProgressEvent(
        stage=StageType.ARCHITECT, status="error", message="LLM timeout"
    ))

    entry = tracker.get_entry(1)
    assert entry.error == "LLM timeout"
    assert entry.current_stage is None


def test_job_tracker_remove():
    """Remove clears the entry for a job ID."""
    tracker = JobTracker.get()
    tracker.update(1, 100, ProgressEvent(
        stage=StageType.INGESTION, status="started", message=""
    ))
    assert tracker.get_entry(1) is not None

    tracker.remove(1)
    assert tracker.get_entry(1) is None


def test_job_tracker_get_all_active():
    """get_all_active returns all tracked entries."""
    tracker = JobTracker.get()
    tracker.update(1, 100, ProgressEvent(
        stage=StageType.INGESTION, status="started", message=""
    ))
    tracker.update(2, 200, ProgressEvent(
        stage=StageType.ARCHITECT, status="started", message=""
    ))

    active = tracker.get_all_active()
    assert len(active) == 2
    ids = {e.job_id for e in active}
    assert ids == {1, 2}


def test_job_tracker_cleanup_stale():
    """Entries older than max_age are removed by cleanup_stale."""
    tracker = JobTracker.get()
    tracker.update(1, 100, ProgressEvent(
        stage=StageType.INGESTION, status="started", message=""
    ))
    # Manually backdate the entry
    entry = tracker.get_entry(1)
    entry.created_at = time.monotonic() - 10000  # 10k seconds ago

    removed = tracker.cleanup_stale(max_age_seconds=1)
    assert removed == 1
    assert tracker.get_entry(1) is None


# ── Cancellation tests ────────────────────────────────────────────────


def test_job_queue_cancel_requested():
    """request_cancel adds job_id to the cancel set."""
    q = JobQueue()
    q.request_cancel(42)
    assert 42 in q._cancel_requested

    q.request_cancel(99)
    assert 42 in q._cancel_requested
    assert 99 in q._cancel_requested


def test_job_cancelled_error_class():
    """JobCancelledError is importable and a proper Exception subclass."""
    from scorm_agents.bot.pipeline_runner import JobCancelledError

    assert issubclass(JobCancelledError, Exception)
    err = JobCancelledError("test")
    assert str(err) == "test"


# ── DB query tests ────────────────────────────────────────────────────


@pytest.mark.asyncio
async def test_get_all_active_jobs(db):
    """Returns only queued/processing jobs, ordered by created_at ASC."""
    await get_or_create_user(db, 1, "Alice")
    j1 = await create_job(db, 1, "/tmp/d1", "First")
    j2 = await create_job(db, 1, "/tmp/d2", "Second")
    j3 = await create_job(db, 1, "/tmp/d3", "Third")

    # Make j2 processing, j3 completed
    await update_job_status(db, j2.id, "processing")
    await update_job_status(db, j3.id, "completed")

    active = await get_all_active_jobs(db)
    assert len(active) == 2
    # j1=queued, j2=processing — both active, oldest first
    assert active[0].id == j1.id
    assert active[1].id == j2.id


@pytest.mark.asyncio
async def test_get_job_with_user(db):
    """Returns (Job, User) tuple with correct data."""
    await get_or_create_user(db, 1, "Alice")
    j = await create_job(db, 1, "/tmp/d1", "My Course")

    result = await get_job_with_user(db, j.id)
    assert result is not None
    job, user = result
    assert job.id == j.id
    assert job.title == "My Course"
    assert user.full_name == "Alice"
    assert user.id == 1


@pytest.mark.asyncio
async def test_get_job_with_user_not_found(db):
    """Returns None for non-existent job."""
    result = await get_job_with_user(db, 99999)
    assert result is None


@pytest.mark.asyncio
async def test_get_failed_jobs(db):
    """Returns only failed jobs, newest first, respects limit."""
    await get_or_create_user(db, 1, "Alice")
    j1 = await create_job(db, 1, "/tmp/d1", "Ok")
    j2 = await create_job(db, 1, "/tmp/d2", "Fail 1")
    j3 = await create_job(db, 1, "/tmp/d3", "Fail 2")

    await update_job_status(db, j1.id, "completed")
    await update_job_status(db, j2.id, "failed",
                            completed_at="2026-01-01T00:00:00")
    await update_job_status(db, j3.id, "failed",
                            completed_at="2026-01-02T00:00:00")

    failed = await get_failed_jobs(db, limit=10)
    assert len(failed) == 2
    assert failed[0].id == j3.id  # newest first

    # Limit works
    one = await get_failed_jobs(db, limit=1)
    assert len(one) == 1


# ── Admin handler structure tests ─────────────────────────────────────


def test_admin_panel_keyboard_has_queue_button():
    """Admin panel keyboard includes the queue button."""
    from scorm_agents.bot.handlers.admin import _admin_panel_keyboard

    kb = _admin_panel_keyboard()
    texts = [btn.text for row in kb.inline_keyboard for btn in row]
    assert "📡 Очередь" in texts


def test_admin_panel_keyboard_button_count():
    """Admin panel keyboard has exactly 5 buttons."""
    from scorm_agents.bot.handlers.admin import _admin_panel_keyboard

    kb = _admin_panel_keyboard()
    total = sum(len(row) for row in kb.inline_keyboard)
    assert total == 5
