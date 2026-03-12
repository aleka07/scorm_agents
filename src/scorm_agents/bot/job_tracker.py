"""In-memory job tracker for real-time admin dashboard visibility.

Provides a singleton ``JobTracker`` that mirrors pipeline progress events,
giving admins instant access to current stage, elapsed time, and error state
for every active job — without hitting the database.

Single-process, single event loop — no locks needed.
"""

from __future__ import annotations

import time
from dataclasses import dataclass, field
from typing import ClassVar

from scorm_agents.progress import ProgressEvent, StageType


@dataclass
class JobTrackerEntry:
    """Live state for a single pipeline job."""

    job_id: int
    user_id: int
    current_stage: StageType | None = None
    stage_started_at: float = 0.0
    stages_done: list[tuple[StageType, float]] = field(default_factory=list)
    error: str | None = None
    created_at: float = field(default_factory=time.monotonic)


class JobTracker:
    """Singleton registry of active pipeline jobs.

    Called from ``TelegramReporter.__call__`` on every progress event
    so the admin dashboard can show live stage information.
    """

    _instance: ClassVar[JobTracker | None] = None

    def __init__(self) -> None:
        self._entries: dict[int, JobTrackerEntry] = {}

    @classmethod
    def get(cls) -> JobTracker:
        """Return the singleton instance (created on first call)."""
        if cls._instance is None:
            cls._instance = cls()
        return cls._instance

    # -- Mutation API (called from pipeline_runner) -------------------------

    def update(self, job_id: int, user_id: int, event: ProgressEvent) -> None:
        """Update tracker state from a pipeline progress event."""
        entry = self._entries.get(job_id)
        if entry is None:
            entry = JobTrackerEntry(job_id=job_id, user_id=user_id)
            self._entries[job_id] = entry

        if event.status == "started":
            entry.current_stage = event.stage
            entry.stage_started_at = time.monotonic()

        elif event.status == "completed":
            elapsed = event.elapsed or 0.0
            entry.stages_done.append((event.stage, elapsed))
            entry.current_stage = None

        elif event.status == "error":
            entry.error = event.message[:500] if event.message else "unknown"
            entry.current_stage = None

    def remove(self, job_id: int) -> None:
        """Remove a job from the tracker (called on completion/cancel)."""
        self._entries.pop(job_id, None)

    # -- Read API (called from admin handlers) ------------------------------

    def get_entry(self, job_id: int) -> JobTrackerEntry | None:
        """Return tracker entry for a specific job, or None."""
        return self._entries.get(job_id)

    def get_all_active(self) -> list[JobTrackerEntry]:
        """Return all currently tracked entries."""
        return list(self._entries.values())

    def cleanup_stale(self, max_age_seconds: float = 7200) -> int:
        """Remove entries older than *max_age_seconds*. Returns count removed."""
        now = time.monotonic()
        stale = [
            jid
            for jid, entry in self._entries.items()
            if (now - entry.created_at) > max_age_seconds
        ]
        for jid in stale:
            del self._entries[jid]
        return len(stale)
