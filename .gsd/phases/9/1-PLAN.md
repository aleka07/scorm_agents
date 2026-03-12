---
phase: 9
plan: 1
wave: 1
---

# Plan 9.1: JobTracker, Cancellation & DB Queries

## Objective
Build the data infrastructure for the admin dashboard: an in-memory `JobTracker` singleton for real-time pipeline stage tracking, cooperative job cancellation via `JobQueue`, new DB query functions for dashboard views, and fix `docs_dir` cleanup (preserve on failure for restart).

## Context
- `.gsd/SPEC.md`
- `.gsd/phases/9/RESEARCH.md`
- `src/scorm_agents/bot/pipeline_runner.py` — `TelegramReporter.__call__`, `run_pipeline_job`
- `src/scorm_agents/bot/queue.py` — `JobQueue`
- `src/scorm_agents/bot/db.py` — existing DB layer
- `src/scorm_agents/bot/models.py` — `Job` model
- `src/scorm_agents/progress.py` — `StageType`, `ProgressEvent`

## Tasks

<task type="auto">
  <name>Create JobTracker singleton</name>
  <files>src/scorm_agents/bot/job_tracker.py (NEW)</files>
  <action>
    Create a new module `src/scorm_agents/bot/job_tracker.py` with a `JobTracker` class:
    
    ```python
    class JobTrackerEntry:
        job_id: int
        user_id: int
        current_stage: StageType | None
        stage_started_at: float
        stages_done: list[tuple[StageType, float]]  # (stage, elapsed)
        error: str | None
    
    class JobTracker:
        _instance: ClassVar[JobTracker | None] = None
        _entries: dict[int, JobTrackerEntry]  # keyed by job_id
        
        @classmethod
        def get() -> JobTracker  # singleton accessor
        
        def update(job_id, user_id, event: ProgressEvent)  # called from TelegramReporter
        def remove(job_id)  # called on job completion/cancel
        def get_entry(job_id) -> JobTrackerEntry | None
        def get_all_active() -> list[JobTrackerEntry]
        def cleanup_stale(max_age_seconds=7200)  # remove entries older than 2h
    ```
    
    The `update()` method mirrors `TelegramReporter.__call__` logic:
    - On "started": set `current_stage`, `stage_started_at = time.monotonic()`
    - On "completed": append to `stages_done`, clear `current_stage`
    - On "error": set `error`, clear `current_stage`
    
    Use `@dataclass` for `JobTrackerEntry`. Keep it simple — no locks needed (single-process, single event loop).
  </action>
  <verify>python -c "from scorm_agents.bot.job_tracker import JobTracker; t = JobTracker.get(); print('OK:', type(t))"</verify>
  <done>JobTracker singleton importable and instantiable. update/remove/get_all_active methods exist.</done>
</task>

<task type="auto">
  <name>Wire JobTracker into TelegramReporter + add cooperative cancellation</name>
  <files>
    src/scorm_agents/bot/pipeline_runner.py
    src/scorm_agents/bot/queue.py
  </files>
  <action>
    **pipeline_runner.py:**
    1. Import `JobTracker` from `job_tracker.py`
    2. In `TelegramReporter.__init__`, accept `job_id: int` and `user_id: int` parameters, store them
    3. In `TelegramReporter.__call__`, after existing logic for each status branch, add:
       `JobTracker.get().update(self._job_id, self._user_id, event)`
    4. In `run_pipeline_job`, pass `job_id` and `job.user_id` to `TelegramReporter(bot, chat_id, job_id=job_id, user_id=job.user_id)`
    5. In `run_pipeline_job` `finally` block: call `JobTracker.get().remove(job_id)`
    6. **Fix cleanup**: Change the `finally` block to only delete `docs_dir` when job status is `"completed"` or `"cancelled"`. Check job status from DB before cleanup:
       ```python
       finally:
           JobTracker.get().remove(job_id)
           # Only clean up docs on success/cancel — preserve for restart on failure
           final_job = await get_job(db, job_id)
           if final_job and final_job.status in ("completed", "cancelled"):
               try:
                   if docs_path.exists():
                       shutil.rmtree(docs_path)
               except Exception:
                   logger.warning(...)
           # Flush Langfuse...
       ```
    7. Add cancellation check points in `run_pipeline_job`. Before each major stage (ingestion, architect, content gen, packaging), import and check `JobQueue`:
       ```python
       # At the start of run_pipeline_job, get queue reference:
       job_queue: JobQueue | None = bot.__dict__.get("_dp_job_queue")
       
       # Before each stage:
       if job_queue and job_id in job_queue._cancel_requested:
           job_queue._cancel_requested.discard(job_id)
           raise JobCancelledError(f"Job {job_id} cancelled by admin")
       ```
    8. Define `JobCancelledError(Exception)` at module level in `pipeline_runner.py`
    
    **queue.py:**
    1. Add `self._cancel_requested: set[int] = set()` to `JobQueue.__init__`
    2. Add method `request_cancel(self, job_id: int) -> None` that adds job_id to the set
    3. In `_worker_loop`, import and catch `JobCancelledError`:
       ```python
       from scorm_agents.bot.pipeline_runner import JobCancelledError
       try:
           await run_pipeline_job(db, bot, job_id, settings)
       except JobCancelledError:
           logger.info("Job %d cancelled", job_id)
           await update_job_status(db, job_id, "cancelled", completed_at=_now_iso())
       except Exception:
           ...
       ```
    4. For queued (not-yet-processing) jobs: the cancel admin handler will check DB status — if still "queued", update directly to "cancelled" in DB + remove from asyncio.Queue. Don't add this logic to JobQueue — handle it in the admin handler (Plan 9.2).
  </action>
  <verify>
    uv run python -c "
from scorm_agents.bot.pipeline_runner import TelegramReporter, JobCancelledError
from scorm_agents.bot.queue import JobQueue
q = JobQueue()
assert hasattr(q, '_cancel_requested')
assert hasattr(q, 'request_cancel')
print('OK')
"
  </verify>
  <done>TelegramReporter writes to JobTracker on every event. JobQueue has cooperative cancellation. run_pipeline_job has 4 cancel check points. docs_dir preserved on failure.</done>
</task>

<task type="auto">
  <name>Add dashboard DB queries</name>
  <files>src/scorm_agents/bot/db.py</files>
  <action>
    Add three new async query functions to the "Admin queries" section of `db.py`:

    1. `get_all_active_jobs(db) -> list[Job]` — returns all jobs with status IN ('queued', 'processing'), ordered by created_at ASC (oldest first = queue order).
    
    2. `get_job_with_user(db, job_id) -> tuple[Job, User] | None` — single query joining jobs and users tables to get both job details and user name for display. Return tuple of (Job, User) or None.
    
    3. `get_failed_jobs(db, limit=10) -> list[Job]` — recent failed jobs (status='failed'), ordered by completed_at DESC, limited. For restart candidates.

    Follow existing patterns in db.py:
    - Use `db.execute(sql, params)` + `await db.fetchall()`/`await db.fetchone()`  
    - Return `Job(...)` / `User(...)` model instances using `**dict(row)`
    - Keep `db.row_factory = aiosqlite.Row` pattern
  </action>
  <verify>uv run python -c "from scorm_agents.bot.db import get_all_active_jobs, get_job_with_user, get_failed_jobs; print('OK')"</verify>
  <done>Three new DB query functions importable and typed correctly.</done>
</task>

## Success Criteria
- [ ] `JobTracker` singleton is importable and functional
- [ ] `TelegramReporter` writes to `JobTracker` on every event
- [ ] `JobQueue` supports cooperative cancellation via `request_cancel()`
- [ ] `run_pipeline_job` has 4 cancellation checkpoints
- [ ] `docs_dir` cleanup only on success/cancel (preserved on failure)
- [ ] Three new DB queries (`get_all_active_jobs`, `get_job_with_user`, `get_failed_jobs`) exist
