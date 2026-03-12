"""Async job queue for sequential SCORM pipeline execution.

Wraps asyncio.Queue to ensure only ONE pipeline job runs at a time,
preventing vLLM/ChromaDB resource collapse under concurrent requests.
"""

from __future__ import annotations

import asyncio
import logging
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from aiogram import Bot
    import aiosqlite
    from scorm_agents.bot.config import BotSettings

logger = logging.getLogger(__name__)


class JobQueue:
    """Sequential job queue — processes one SCORM generation job at a time."""

    def __init__(self) -> None:
        self._queue: asyncio.Queue[int] = asyncio.Queue()
        self._worker_task: asyncio.Task | None = None
        self._running = False
        self._cancel_requested: set[int] = set()

    def request_cancel(self, job_id: int) -> None:
        """Mark a job for cooperative cancellation (checked in pipeline_runner)."""
        self._cancel_requested.add(job_id)

    async def enqueue(self, job_id: int) -> int:
        """Add a job ID to the queue. Returns current queue size."""
        await self._queue.put(job_id)
        return self._queue.qsize()

    def start_worker(
        self,
        db: "aiosqlite.Connection",
        bot: "Bot",
        settings: "BotSettings",
    ) -> None:
        """Start the background worker loop."""
        self._running = True
        self._worker_task = asyncio.create_task(
            self._worker_loop(db, bot, settings),
            name="job-queue-worker",
        )
        logger.info("Job queue worker started (sequential mode)")

    async def stop(self) -> None:
        """Cancel the worker and drain the queue."""
        self._running = False
        if self._worker_task and not self._worker_task.done():
            self._worker_task.cancel()
            try:
                await self._worker_task
            except asyncio.CancelledError:
                pass
        logger.info("Job queue worker stopped")

    @property
    def qsize(self) -> int:
        """Current number of waiting jobs."""
        return self._queue.qsize()

    async def _worker_loop(
        self,
        db: "aiosqlite.Connection",
        bot: "Bot",
        settings: "BotSettings",
    ) -> None:
        """Dequeue and process jobs one at a time."""
        # Import here to avoid circular imports — pipeline_runner depends on queue
        from scorm_agents.bot.pipeline_runner import JobCancelledError, run_pipeline_job

        while self._running:
            try:
                job_id = await self._queue.get()

                # Check if job was cancelled while queued
                from scorm_agents.bot.db import get_job, update_job_status

                job = await get_job(db, job_id)
                if not job or job.status == "cancelled":
                    logger.info("Job %d already cancelled — skipping", job_id)
                    self._queue.task_done()
                    continue

                logger.info("Dequeued job %d — starting pipeline", job_id)
                try:
                    await run_pipeline_job(db, bot, job_id, settings)
                except JobCancelledError:
                    logger.info("Job %d cancelled by admin", job_id)
                    from scorm_agents.bot.pipeline_runner import _now_iso

                    await update_job_status(
                        db, job_id, "cancelled", completed_at=_now_iso()
                    )
                except Exception:
                    logger.exception("Job %d failed with unhandled exception", job_id)
                finally:
                    self._queue.task_done()
            except asyncio.CancelledError:
                break
            except Exception:
                logger.exception("Worker loop error")
                await asyncio.sleep(1)  # prevent tight loop on repeated errors
