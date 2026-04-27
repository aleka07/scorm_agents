"""Tests for bot queue engine, TelegramReporter, and job DB operations."""

import asyncio
import os
import tempfile
import time
from unittest.mock import AsyncMock, MagicMock, patch

import pytest
import pytest_asyncio

from scorm_agents.bot.db import (
    create_job,
    get_job,
    get_queued_jobs_count,
    get_or_create_user,
    get_user_jobs,
    init_db,
    update_job_status,
)
from scorm_agents.bot.queue import JobQueue
from scorm_agents.progress import ProgressEvent, StageType


@pytest_asyncio.fixture
async def db():
    """Provide a temporary database connection."""
    with tempfile.TemporaryDirectory() as d:
        conn = await init_db(os.path.join(d, "test.db"))
        yield conn
        await conn.close()


# ── Job DB tests ─────────────────────────────────────────────────────


@pytest.mark.asyncio
async def test_create_job(db):
    """Creating a job produces a queued record."""
    await get_or_create_user(db, 1, "Alice")
    job = await create_job(db, 1, "/tmp/docs")
    assert job.status == "queued"
    assert job.docs_dir == "/tmp/docs"
    assert job.id is not None


@pytest.mark.asyncio
async def test_update_job_status(db):
    """Status transitions work correctly."""
    await get_or_create_user(db, 1, "Alice")
    job = await create_job(db, 1, "/tmp/docs")

    await update_job_status(db, job.id, "processing", started_at="2026-01-01T00:00:00")
    updated = await get_job(db, job.id)
    assert updated.status == "processing"
    assert updated.started_at is not None

    await update_job_status(
        db, job.id, "completed", zip_path="/tmp/out.zip", completed_at="2026-01-01T01:00:00"
    )
    updated = await get_job(db, job.id)
    assert updated.status == "completed"
    assert updated.zip_path == "/tmp/out.zip"


@pytest.mark.asyncio
async def test_update_job_status_failed(db):
    """Failed status includes error message."""
    await get_or_create_user(db, 1, "Alice")
    job = await create_job(db, 1, "/tmp/docs")

    await update_job_status(
        db, job.id, "failed",
        error_message="LLM timeout",
        completed_at="2026-01-01T00:30:00",
    )
    updated = await get_job(db, job.id)
    assert updated.status == "failed"
    assert updated.error_message == "LLM timeout"


@pytest.mark.asyncio
async def test_get_queued_jobs_count(db):
    """Counts pending (queued + processing) jobs."""
    await get_or_create_user(db, 1, "Alice")
    assert await get_queued_jobs_count(db) == 0

    j1 = await create_job(db, 1, "/tmp/d1")
    j2 = await create_job(db, 1, "/tmp/d2")
    assert await get_queued_jobs_count(db) == 2

    await update_job_status(db, j1.id, "processing")
    assert await get_queued_jobs_count(db) == 2  # processing also counts

    await update_job_status(db, j1.id, "completed")
    assert await get_queued_jobs_count(db) == 1  # only j2 queued


@pytest.mark.asyncio
async def test_get_user_jobs(db):
    """Returns jobs for a specific user."""
    await get_or_create_user(db, 1, "Alice")
    await get_or_create_user(db, 2, "Bob")

    await create_job(db, 1, "/tmp/alice1")
    await create_job(db, 1, "/tmp/alice2")
    await create_job(db, 2, "/tmp/bob1")

    alice_jobs = await get_user_jobs(db, 1)
    assert len(alice_jobs) == 2
    bob_jobs = await get_user_jobs(db, 2)
    assert len(bob_jobs) == 1


@pytest.mark.asyncio
async def test_get_job_not_found(db):
    """Non-existent job returns None."""
    assert await get_job(db, 999) is None


@pytest.mark.asyncio
async def test_create_job_with_title(db):
    """Job with title persists correctly."""
    await get_or_create_user(db, 1, "Alice")
    job = await create_job(db, 1, "/tmp/docs", title="Go Basics")
    assert job.title == "Go Basics"

    fetched = await get_job(db, job.id)
    assert fetched.title == "Go Basics"


# ── Queue engine tests ───────────────────────────────────────────────


@pytest.mark.asyncio
async def test_queue_enqueue_returns_size():
    """Enqueue returns current queue size."""
    q = JobQueue()
    size1 = await q.enqueue(1)
    assert size1 == 1
    size2 = await q.enqueue(2)
    assert size2 == 2


@pytest.mark.asyncio
async def test_queue_processes_sequentially(db):
    """Queue worker processes jobs one at a time in order."""
    # Create real DB jobs so the cancel-check in _worker_loop finds them
    await get_or_create_user(db, 1, "Alice")
    j1 = await create_job(db, 1, "/tmp/d1", "Job 1")
    j2 = await create_job(db, 1, "/tmp/d2", "Job 2")
    j3 = await create_job(db, 1, "/tmp/d3", "Job 3")

    processed = []

    async def mock_run(db_, bot_, job_id_, settings_):
        await asyncio.sleep(0.05)  # simulate work
        processed.append(job_id_)

    q = JobQueue()
    await q.enqueue(j1.id)
    await q.enqueue(j2.id)
    await q.enqueue(j3.id)

    with patch("scorm_agents.bot.pipeline_runner.run_pipeline_job", side_effect=mock_run):
        q.start_worker(db, MagicMock(), MagicMock())
        # Wait for all 3 jobs to process
        await asyncio.sleep(0.5)
        await q.stop()

    assert processed == [j1.id, j2.id, j3.id]


@pytest.mark.asyncio
async def test_queue_failed_job_doesnt_block(db):
    """A failed job doesn't prevent the next job from processing."""
    # Create real DB jobs so the cancel-check in _worker_loop finds them
    await get_or_create_user(db, 1, "Alice")
    j1 = await create_job(db, 1, "/tmp/d1", "Fail")
    j2 = await create_job(db, 1, "/tmp/d2", "OK")

    processed = []

    async def mock_run(db_, bot_, job_id_, settings_):
        if job_id_ == j1.id:
            raise RuntimeError("boom")
        processed.append(job_id_)

    q = JobQueue()
    await q.enqueue(j1.id)
    await q.enqueue(j2.id)

    with patch("scorm_agents.bot.pipeline_runner.run_pipeline_job", side_effect=mock_run):
        q.start_worker(db, MagicMock(), MagicMock())
        await asyncio.sleep(0.3)
        await q.stop()

    assert j2.id in processed


# ── TelegramReporter tests ───────────────────────────────────────────


@pytest.mark.asyncio
async def test_reporter_formats_started_event():
    """Reporter sends a started message on stage start."""
    from scorm_agents.bot.pipeline_runner import TelegramReporter

    bot = AsyncMock()
    bot.send_message = AsyncMock(return_value=MagicMock(message_id=1))
    reporter = TelegramReporter(bot, chat_id=123, throttle_seconds=0)

    event = ProgressEvent(
        stage=StageType.INGESTION,
        status="started",
        message="Beginning ingestion",
    )
    reporter(event)
    await asyncio.sleep(0.1)  # let the async task run

    bot.send_message.assert_called_once()
    call_args = bot.send_message.call_args
    text = call_args.kwargs["text"]
    # Plan 4.3 consolidated format: header + stage lines with localized labels
    assert "📦" in text
    assert "Processing documents" in text
    assert "⏳" in text  # current stage marker


@pytest.mark.asyncio
async def test_reporter_throttles_edits():
    """Reporter skips edits within throttle window."""
    from scorm_agents.bot.pipeline_runner import TelegramReporter

    bot = AsyncMock()
    bot.send_message = AsyncMock(return_value=MagicMock(message_id=1))
    bot.edit_message_text = AsyncMock()
    reporter = TelegramReporter(bot, chat_id=123, throttle_seconds=5.0)

    # First event — sends
    reporter(ProgressEvent(stage=StageType.INGESTION, status="started", message="Start"))
    await asyncio.sleep(0.1)
    assert bot.send_message.call_count == 1

    # Second immediately — throttled (not forced)
    reporter(ProgressEvent(stage=StageType.INGESTION, status="progress", message="Chunk 1"))
    await asyncio.sleep(0.1)
    assert bot.edit_message_text.call_count == 0  # throttled


@pytest.mark.asyncio
async def test_reporter_forced_on_complete():
    """Reporter always sends on completed events (force=True)."""
    from scorm_agents.bot.pipeline_runner import TelegramReporter

    bot = AsyncMock()
    bot.send_message = AsyncMock(return_value=MagicMock(message_id=1))
    bot.edit_message_text = AsyncMock()
    reporter = TelegramReporter(bot, chat_id=123, throttle_seconds=5.0)

    # First event
    reporter(ProgressEvent(stage=StageType.INGESTION, status="started", message="Start"))
    await asyncio.sleep(0.1)

    # Complete event — forced through throttle
    reporter(ProgressEvent(
        stage=StageType.INGESTION, status="completed", message="Done", elapsed=10.5,
    ))
    await asyncio.sleep(0.1)
    assert bot.edit_message_text.call_count == 1
    text = bot.edit_message_text.call_args.kwargs["text"]
    assert "✅" in text
    assert "10.5s" in text
