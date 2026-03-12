---
phase: 9
plan: 2
wave: 1
---

# Plan 9.2: Admin Dashboard Screens

## Objective
Add three new admin sub-screens to `admin.py` with refresh, cancel, and restart capabilities. Wire new buttons into the existing admin panel keyboard. All new handlers follow existing patterns (AdminFilter, safe_callback_answer, edit_text with reply_markup).

## Context
- `.gsd/phases/9/RESEARCH.md`
- `src/scorm_agents/bot/handlers/admin.py` — existing admin handlers
- `src/scorm_agents/bot/job_tracker.py` — JobTracker (from Plan 9.1)
- `src/scorm_agents/bot/queue.py` — JobQueue with cancel support (from Plan 9.1)
- `src/scorm_agents/bot/db.py` — new dashboard DB queries (from Plan 9.1)
- `src/scorm_agents/bot/keyboards.py`

## Tasks

<task type="auto">
  <name>Add dashboard buttons to admin panel + implement queue/history/detail screens</name>
  <files>src/scorm_agents/bot/handlers/admin.py</files>
  <action>
    **1. Update `_admin_panel_keyboard()`** — add new dashboard buttons:
    ```python
    def _admin_panel_keyboard():
        return types.InlineKeyboardMarkup(inline_keyboard=[
            [types.InlineKeyboardButton(text="📡 Очередь", callback_data="admin_queue")],
            [types.InlineKeyboardButton(text="👥 Пользователи", callback_data="admin_users")],
            [types.InlineKeyboardButton(text="📈 Статистика", callback_data="admin_stats")],
            [types.InlineKeyboardButton(text="📋 Логи генераций", callback_data="admin_logs")],
            [types.InlineKeyboardButton(text="🏠 Меню", callback_data="back_menu")],
        ])
    ```
    
    **2. Add `cb_admin_queue` handler** (callback_data="admin_queue"):
    - Import `JobTracker` and `get_all_active_jobs`
    - Read active entries from `JobTracker.get().get_all_active()`
    - Read active jobs from DB via `get_all_active_jobs(db)`
    - Render a screen showing:
      - Currently processing job: stage, elapsed time (from tracker), user_id, title
      - Queued jobs: position, user_id, title
      - If no active jobs: "✅ Очередь пуста"
    - Each job line is a button → `admin_job_{job_id}` to drill into details
    - Add "🔄 Обновить" button (callback_data="admin_queue") — pressing it re-runs this handler
    - Add "◀️ Админ-панель" button (callback_data="admin_back")
    
    **3. Add `cb_admin_job_detail` handler** (callback_data prefix="admin_job_"):
    - Extract `job_id` from callback_data: `int(callback.data.split("_")[-1])`
    - Import `get_job_with_user` from `db.py`
    - Fetch job + user from DB
    - If job has tracker entry (in-memory), show live stage info
    - Render detailed view:
      - Title, user name, status, created_at, started_at, elapsed
      - Current stage + detail (if processing)
      - Error message (if failed, full — up to 500 chars)
    - Action buttons based on status:
      - Processing: "🚫 Отменить" (callback_data="admin_cancel_{job_id}")
      - Failed: "🔄 Перезапуск" (callback_data="admin_restart_{job_id}")
      - Queued: "🚫 Отменить" (callback_data="admin_cancel_{job_id}")
    - Always show "◀️ Очередь" (callback_data="admin_queue") and "◀️ Админ-панель" (callback_data="admin_back")
    
    **4. Add `cb_admin_cancel` handler** (callback_data prefix="admin_cancel_"):
    - Extract `job_id` from callback_data
    - Get job from DB — check current status
    - If status == "queued": update DB directly to "cancelled" + completed_at. No need to touch JobQueue (it won't find the job when dequeued, but we should handle that gracefully — in `_worker_loop`, after dequeue check DB status; if cancelled, skip).
    - If status == "processing": call `job_queue.request_cancel(job_id)` where `job_queue = callback.bot.__dict__.get("_dp_job_queue")`
    - Show confirmation message: "🚫 Задание #{job_id} отменяется..."
    - Redirect back to queue screen (edit message with queue content)
    
    **5. Add `cb_admin_restart` handler** (callback_data prefix="admin_restart_"):
    - Extract `job_id` from callback_data
    - Get job from DB — verify status == "failed"
    - Verify `docs_dir` still exists (Path(job.docs_dir).exists())
    - If docs missing: show error "❌ Файлы не найдены, перезапуск невозможен"
    - If docs exist: create a new job via `create_job(db, job.user_id, job.docs_dir, job.title)`, enqueue via `job_queue.enqueue(new_job.id)`
    - Show confirmation: "🔄 Задание перезапущено → #{new_job.id}"
    - Redirect back to queue screen
    
    **6. Update `cb_admin_logs`** — enhance with clickable job detail links:
    - Each job line becomes a button → `admin_job_{job_id}` (existing text in description, button to drill in)
    - ALTERNATIVE: Keep text-based logs but add "📡 Очередь" button to navigate to live view
    - Keep existing format, just add the queue button to the bottom keyboard
    
    **Important patterns to follow:**
    - All handlers: `db = callback.bot.__dict__.get("_dp_db")`
    - All handlers: `await safe_callback_answer(callback)` at end
    - All handlers: `callback.message.edit_text(...)` with `reply_markup=`
    - Callback data: `admin_*` prefix (already filtered by AdminFilter on the router)
    - Use `F.data == "admin_queue"` for exact match, `F.data.startswith("admin_job_")` for prefix match
  </action>
  <verify>uv run python -c "from scorm_agents.bot.handlers.admin import admin_router; handlers = [h.callback for h in admin_router.callback_query.handlers]; print(f'{len(handlers)} callback handlers registered')"</verify>
  <done>Admin panel has "📡 Очередь" button. Queue, job detail, cancel, restart handlers all work. Refresh button re-renders from live data.</done>
</task>

<task type="auto">
  <name>Handle cancelled jobs in worker loop</name>
  <files>src/scorm_agents/bot/queue.py</files>
  <action>
    In `_worker_loop`, after dequeuing a job_id, check DB status before processing:
    ```python
    job_id = await self._queue.get()
    # Check if job was cancelled while queued
    from scorm_agents.bot.db import get_job
    job = await get_job(db, job_id)
    if not job or job.status == "cancelled":
        logger.info("Job %d already cancelled — skipping", job_id)
        self._queue.task_done()
        continue
    ```
    This handles the case where admin cancels a queued job before the worker picks it up.
  </action>
  <verify>uv run python -c "from scorm_agents.bot.queue import JobQueue; print('OK')"</verify>
  <done>Worker loop skips cancelled jobs. No crash when cancelled job is dequeued.</done>
</task>

## Success Criteria
- [ ] Admin panel keyboard has "📡 Очередь" button
- [ ] Queue screen shows processing + queued jobs with live stage data
- [ ] "🔄 Обновить" button refreshes queue screen
- [ ] Job detail screen shows full info with cancel/restart buttons
- [ ] Cancel works for both queued and processing jobs
- [ ] Restart creates new job from failed job's docs_dir
- [ ] Worker loop gracefully skips cancelled jobs
