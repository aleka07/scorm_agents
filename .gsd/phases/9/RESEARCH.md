---
phase: 9
level: 2
researched_at: 2026-03-12
---

# Phase 9 Research — Admin Real-time Dashboard

## Questions Investigated

1. How to expose live pipeline stage progress to the admin panel?
2. How to implement "refresh on demand" in Telegram inline keyboards?
3. How to cancel a running pipeline job safely?
4. How to restart a failed job?
5. What DB schema changes are needed for dashboard queries?

## Findings

### 1. In-Memory Pipeline Stage Tracking

**Current state:** `TelegramReporter` in `pipeline_runner.py` tracks per-job stage progress (current stage, elapsed time, completed stages), but it only sends to the **user's** chat. The admin has no access to this real-time data.

**Approach:** Create a singleton `JobTracker` registry that `TelegramReporter` also writes to. Each entry stores:
- `job_id`, `user_id`, `current_stage: StageType | None`
- `stage_started_at: float`
- `stages_done: list[tuple[StageType, float]]` (stage + elapsed)
- `error: str | None`

The `TelegramReporter.__call__` already handles all stage transitions — we just add a parallel write to the registry. Admin handlers read from this registry for live status. On job completion/failure, the entry is cleared (the DB record persists for history).

**Why not a DB column for `current_stage`?** We already update `status` in DB, but pipeline stage is too granular for DB writes (would mean 8+ DB updates per job just for stage tracking). In-memory is fine since the bot runs as a single process. If the bot restarts, in-flight jobs would be lost anyway (asyncio.Queue is not persistent).

**Recommendation:** In-memory singleton `JobTracker` class, written to from `TelegramReporter.__call__`, read from admin handlers.

### 2. Telegram Inline Keyboard "Refresh"

**Current state:** Admin panel screens are static — once rendered, they show stale data.

**Approach:** Add a "🔄 Обновить" (Refresh) button to dashboard screens. When clicked, the callback handler re-queries the data and calls `edit_message_text` with the new content. This is the standard aiogram pattern — no auto-refresh needed (Telegram has no push-edit-to-client mechanism without periodic background tasks, which would hit rate limits).

**Anti-pattern:** Don't use periodic `asyncio.create_task` to auto-edit dashboard messages — Telegram rate limits are 30 msg/sec globally. A manual refresh button is the Telegram-native UX pattern.

**Recommendation:** Manual "🔄 Обновить" button. Each dashboard screen callback re-renders from DB + `JobTracker` on every press.

### 3. Job Cancellation

**Current state:** `JobQueue._worker_loop` calls `run_pipeline_job(db, bot, job_id, settings)` inside a `try/except`. There is no mechanism to signal cancellation to the running pipeline.

**Approach:** 
1. Add a `_cancel_requested: set[int]` to `JobQueue` (set of job IDs to cancel).
2. Add a public `request_cancel(job_id)` method.
3. In `run_pipeline_job`, check `job_queue._cancel_requested` before each major stage (4 check points). If the job ID is in the set, raise a `JobCancelledError`.
4. The worker loop catches `JobCancelledError`, marks the job as `"cancelled"` in DB, and continues to the next job.
5. For currently **queued** (not yet processing) jobs: drain and re-enqueue all items except the cancelled one, or use a separate cancel set that the worker checks before starting.

**Key insight:** We can NOT use `asyncio.Task.cancel()` directly because the worker loop processes jobs sequentially in a single task. Cancelling the task would kill the entire worker. Instead, use **cooperative cancellation** via a shared set.

**New status value:** Add `"cancelled"` to the Job status enum (alongside queued/processing/completed/failed).

**Recommendation:** Cooperative cancellation via `_cancel_requested: set[int]` on `JobQueue`, checked at stage boundaries in `run_pipeline_job`.

### 4. Job Restart

**Approach:** Restart = create a new job with the same `docs_dir` and `title`, then enqueue it. However, there's a complication: `run_pipeline_job` cleans up `docs_dir` in `finally`. If the original docs were deleted, restart is impossible.

**Options:**
- **A) Don't clean up on failure** — only clean up on success/cancel. This preserves docs for restart.
- **B) Copy docs before cleanup** — too wasteful for large uploads.
- **C) Skip restart entirely for v1** — defer to a later phase.

**Recommendation:** Option A — modify `finally` block to only clean up `docs_dir` when job status is `"completed"` or `"cancelled"`. For failed jobs, preserve files. Add a `restart_job` function that creates a new Job row copying `docs_dir` and `title`, then enqueues it. Also add a cleanup endpoint for admins to manually purge old failed job files.

### 5. Dashboard Screens Design

Three new admin sub-screens, accessible from the admin panel:

| Screen | Data Source | Content |
|--------|-------------|---------|
| 📡 Live Queue | `JobTracker` (in-memory) + DB active jobs | Currently processing job (stage, elapsed), queued jobs with position |
| 📜 Job History | `get_recent_jobs(db)` + enhanced | Status, elapsed time, error message (truncated), user info |
| 🔧 Job Details | `get_job(db, job_id)` + `JobTracker` | Full error message, cancel/restart buttons |

### 6. New DB Queries Needed

| Query | Purpose |
|-------|---------|
| `get_all_active_jobs(db)` | All jobs with status IN ('queued', 'processing'), ordered by created_at |
| `get_job_with_user(db, job_id)` | Job JOIN user to get user name for display |
| `get_failed_jobs(db, limit)` | Recent failed jobs for restart candidates |

These are straightforward extensions of existing patterns in `db.py`.

## Decisions Made

| Decision | Choice | Rationale |
|----------|--------|-----------|
| Stage tracking | In-memory singleton | Too granular for DB; single-process bot makes in-memory safe |
| Refresh mechanism | Manual "🔄" button | Telegram rate limits prevent auto-refresh; standard UX pattern |
| Cancellation | Cooperative via shared set | Can't cancel asyncio.Task (kills worker); cooperative is safe |
| Job status addition | Add "cancelled" | Clean distinction from "failed" (user-initiated vs. error) |
| Restart approach | Preserve docs on failure | Enables restart; cleanup only on success/cancel |
| Dashboard scope | 3 new screens | Queue view, job history (enhanced logs), per-job detail with actions |

## Patterns to Follow

- **Existing admin callback pattern**: All handlers use `callback.bot.__dict__.get("_dp_db")` for DB access, `safe_callback_answer(callback)` for stale query handling, `_admin_panel_keyboard()` for back navigation.
- **Callback data convention**: `admin_{action}` prefix, e.g. `admin_queue`, `admin_job_42`, `admin_cancel_42`.
- **Message editing**: Always use `.edit_text()` with `reply_markup=` to keep inline keyboards attached.
- **AdminFilter**: Already applied to the entire `admin_router` — all new handlers inherit it.

## Anti-Patterns to Avoid

- **Auto-refresh via background tasks**: Will hit Telegram rate limits and waste resources.
- **Storing pipeline stage in DB**: Too many writes for transient data; DB should store final state only.
- **Cancelling asyncio.Task directly**: Would kill the worker loop, not just the current job.
- **Exposing `docs_dir` paths in admin UI**: Filesystem paths are meaningless to admins; show job title + user instead.

## Dependencies Identified

| Package | Version | Purpose |
|---------|---------|---------|
| (none) | - | No new dependencies — all features use existing aiogram, aiosqlite, asyncio |

## Risks

- **Race condition on cancellation**: Job might complete between admin pressing cancel and the check happening. Mitigation: check job status in DB before and after cancel; idempotent handling.
- **Memory leak in JobTracker**: If jobs crash without cleanup, tracker entries persist. Mitigation: TTL-based cleanup or periodic sweep of stale entries (> 2 hours old).
- **Restart with missing files**: If admin manually deletes upload dir, restart fails. Mitigation: check `docs_dir` exists before restart, show error if missing.

## Ready for Planning

- [x] Questions answered
- [x] Approach selected
- [x] Dependencies identified
- [x] No new dependencies required
