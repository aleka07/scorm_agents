---
phase: 3
plan: 1
wave: 1
---

# Plan 3.1: Task Queue Engine + Document Upload Handler

## Objective
Build the core task queue (asyncio.Queue) and the Telegram document upload handler. Users send PDF/DOCX/PPTX files in chat → bot downloads them to a temp directory → creates a job record in SQLite → enqueues the job. The queue worker processes jobs sequentially (1 at a time) to prevent vLLM resource collapse.

## Context
- .gsd/SPEC.md — Queue requirements (§ Inter-Request Queue, § Parallelism Strategy)
- src/scorm_agents/bot/main.py — Bot startup/shutdown hooks (queue worker starts here)
- src/scorm_agents/bot/db.py — SQLite layer (needs `jobs` table)
- src/scorm_agents/bot/models.py — Pydantic models (needs `Job` model)
- src/scorm_agents/bot/config.py — BotSettings (needs queue config)
- src/scorm_agents/bot/states.py — FSM states (needs upload states)
- src/scorm_agents/bot/handlers/commands.py — `create_course` callback placeholder to replace

## Tasks

<task type="auto">
  <name>Add Job model + DB schema migration</name>
  <files>
    src/scorm_agents/bot/models.py
    src/scorm_agents/bot/db.py
  </files>
  <action>
    1. Add `Job` Pydantic model to `models.py`:
       - id: int (autoincrement)
       - user_id: int
       - status: str (queued | processing | completed | failed)
       - docs_dir: str (temp path to uploaded files)
       - title: str | None (auto-detected or user-provided)
       - zip_path: str | None
       - error_message: str | None
       - queue_position: int | None
       - created_at: datetime
       - started_at: datetime | None
       - completed_at: datetime | None

    2. In `db.py`, add `jobs` table to `_SCHEMA`:
       ```sql
       CREATE TABLE IF NOT EXISTS jobs (
           id           INTEGER PRIMARY KEY AUTOINCREMENT,
           user_id      INTEGER NOT NULL REFERENCES users(id),
           status       TEXT NOT NULL DEFAULT 'queued',
           docs_dir     TEXT NOT NULL,
           title        TEXT,
           zip_path     TEXT,
           error_message TEXT,
           created_at   TEXT NOT NULL,
           started_at   TEXT,
           completed_at TEXT
       );
       CREATE INDEX IF NOT EXISTS idx_jobs_user ON jobs(user_id);
       CREATE INDEX IF NOT EXISTS idx_jobs_status ON jobs(status);
       ```

    3. Add DB functions in `db.py`:
       - `create_job(db, user_id, docs_dir) -> Job`
       - `update_job_status(db, job_id, status, **kwargs)` — update status + optional zip_path, error_message, started_at, completed_at
       - `get_job(db, job_id) -> Job | None`
       - `get_user_jobs(db, user_id) -> list[Job]`
       - `get_queued_jobs_count(db) -> int`
       - `_row_to_job(row) -> Job`
  </action>
  <verify>uv run pytest tests/test_bot_db.py -v</verify>
  <done>Job model exists, DB schema includes jobs table, all DB functions work with new tests passing</done>
</task>

<task type="auto">
  <name>Queue engine + document upload handler</name>
  <files>
    src/scorm_agents/bot/queue.py [NEW]
    src/scorm_agents/bot/handlers/upload.py [NEW]
    src/scorm_agents/bot/config.py
    src/scorm_agents/bot/states.py
    src/scorm_agents/bot/main.py
    src/scorm_agents/bot/handlers/__init__.py
    src/scorm_agents/bot/handlers/commands.py
  </files>
  <action>
    1. Create `src/scorm_agents/bot/queue.py` — the queue engine:
       - `JobQueue` class wrapping `asyncio.Queue`
       - `enqueue(job_id: int)` — put job_id on the queue
       - `start_worker(db, bot, settings)` — async loop: dequeue job_id, call pipeline runner (stub for now — Plan 3.2 fills it in), update job status
       - `stop()` — cancel worker task
       - Worker processes ONE job at a time (sequential)
       - On job start: update job status to 'processing', set started_at
       - On job success: status='completed', set zip_path + completed_at
       - On job failure: status='failed', set error_message + completed_at
       - After each job: send Telegram message to user (job done / failed)

    2. Create `src/scorm_agents/bot/handlers/upload.py`:
       - `upload_router = Router(name="upload")`
       - Handle `Message` with `content_type` in (document,) for PDF/DOCX/PPTX
       - On document received:
         a. Check user is registered (has phone)
         b. Download file via `bot.download(file_id)` to a temp dir under `data/uploads/{user_id}/{job_id}/`
         c. If user sends multiple docs before "done", accumulate them (use FSM state `UploadStates.collecting`)
         d. Provide inline keyboard: "✅ Готово — создать курс" / "📎 Добавить ещё файл"
         e. On "done" callback: create job in DB, enqueue, confirm with queue position
       - Validate file extensions (reject non-PDF/DOCX/PPTX)
       - Validate file size (Telegram max is 20MB per file)

    3. Add `UploadStates` to `states.py`:
       - `collecting` — user is uploading files (waiting for more or "done")

    4. Add to `BotSettings` in `config.py`:
       - `queue_workers: int = 1` (SCORM_TELEGRAM_QUEUE_WORKERS)
       - `upload_dir: str = "./data/uploads"` (SCORM_TELEGRAM_UPLOAD_DIR)

    5. Wire into `main.py`:
       - Import `upload_router`, include BEFORE `conversation_router`
       - Import `JobQueue`, create instance, start worker on startup, stop on shutdown
       - Store queue in `dp["queue"]` for handler access

    6. Replace placeholder in `commands.py`:
       - `cb_create_course` → guide user to upload documents instead of "in development"
  </action>
  <verify>uv run pytest tests/ -k "bot" -v</verify>
  <done>Document upload handler accepts files, queue engine starts/stops cleanly, handler wired into main.py</done>
</task>

## Success Criteria
- [ ] `jobs` table created in SQLite schema
- [ ] `Job` model exists with all required fields
- [ ] DB CRUD for jobs works (create, update status, query)
- [ ] Queue engine processes jobs sequentially
- [ ] Document upload handler accepts PDF/DOCX/PPTX files
- [ ] Multi-file upload with "done" button works
- [ ] Invalid file types are rejected with user-friendly message
- [ ] Queue position reported to user after enqueue
