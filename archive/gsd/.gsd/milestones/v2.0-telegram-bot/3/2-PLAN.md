---
phase: 3
plan: 2
wave: 1
---

# Plan 3.2: Pipeline Integration + Progress-to-Chat

## Objective
Bridge the bot's queue worker to the actual SCORM pipeline. When a job is dequeued, run the full pipeline (ingest → auto-architect → write → assess → package) and stream real-time progress updates to the user's Telegram chat. Skip the interactive architect approval (auto-approve for bot — user already discussed goals via LLM chat).

## Context
- src/scorm_agents/bot/queue.py — Queue worker (from Plan 3.1, currently has a stub runner)
- src/scorm_agents/pipeline.py — LangGraph pipeline (`run_pipeline`)
- src/scorm_agents/ingestion/__init__.py — `ingest_documents`
- src/scorm_agents/architect/agent.py — `run_architect`
- src/scorm_agents/scorm/packager.py — `package_course`
- src/scorm_agents/progress.py — ProgressEvent, ProgressCallback, StageTracker
- src/scorm_agents/config.py — Settings (pipeline config, separate from BotSettings)
- src/scorm_agents/cli.py — Reference for pipeline invocation flow (lines 86-203)
- src/scorm_agents/tracing.py — Langfuse handler

## Tasks

<task type="auto">
  <name>Create TelegramReporter + pipeline runner</name>
  <files>
    src/scorm_agents/bot/pipeline_runner.py [NEW]
    src/scorm_agents/bot/queue.py
  </files>
  <action>
    1. Create `src/scorm_agents/bot/pipeline_runner.py`:
       - `TelegramReporter` class implementing `ProgressCallback` protocol:
         - Constructor takes `bot: Bot`, `chat_id: int`
         - `__call__(self, event: ProgressEvent)` → edits a status message in the user's chat
         - Throttle edits to max 1 per 3 seconds (Telegram rate limits)
         - Format: "⏳ Stage 2/4: Course Structure Design\n  Analyzing documents..."
         - On stage complete: "✅ Stage 2/4 complete (45.2s)"
         - On error: "❌ Stage 3/4 failed: {error}"

       - `run_pipeline_job(db, bot, job_id, settings)` async function:
         a. Load job from DB
         b. Send initial status message to user: "🚀 Начинаю генерацию курса..."
         c. Create `TelegramReporter(bot, user_id)` 
         d. Create pipeline `Settings()` from env (NOT BotSettings — pipeline has its own config)
         e. Run pipeline stages in order (same as cli.py lines 86-203 but non-interactive):
            - `ingest_documents(docs_dir, settings, on_progress=reporter, callbacks=callbacks)`
            - `run_architect(settings, doc_ids=doc_ids, callbacks=callbacks)` — NO interactive approval, auto-accept
            - `run_pipeline(settings, structure, doc_ids=doc_ids, on_progress=reporter, callbacks=callbacks)`
            - `package_course(output_dir, structure, content, assessment, mastery_score=70, html_renderer=renderer, on_progress=reporter)`
         f. On success: update job status, send ZIP to user via `bot.send_document()`
         g. On failure: update job status with error, send error message to user
         h. Clean up temp upload directory after completion

    2. Wire `run_pipeline_job` into `queue.py`:
       - Replace the stub in the worker loop with a call to `run_pipeline_job`
       - Pass `db`, `bot`, `job_id`, `settings` to the runner

    **Important design decisions:**
    - The architect runs in AUTO mode (no user interaction) — it auto-approves the first structure
    - If the user provided goals via LLM chat, those could be passed as well (nice-to-have, not blocking)
    - Langfuse tracing is enabled if configured in .env (same as CLI)
    - Output dir per job: `data/output/{user_id}/{job_id}/`
  </action>
  <verify>uv run pytest tests/ -k "bot" -v</verify>
  <done>Pipeline runner integrates all stages, TelegramReporter sends progress to chat, queue worker calls real pipeline</done>
</task>

<task type="auto">
  <name>Add unit tests for queue and pipeline runner</name>
  <files>
    tests/test_bot_queue.py [NEW]
    tests/test_bot_db.py
  </files>
  <action>
    1. Create `tests/test_bot_queue.py`:
       - Test `TelegramReporter` formats progress events correctly (mock bot)
       - Test `TelegramReporter` throttles edits (doesn't spam Telegram)
       - Test `JobQueue.enqueue` adds job to queue
       - Test queue worker processes jobs sequentially (mock pipeline runner)
       - Test failed job doesn't block queue (next job starts)

    2. Add to `tests/test_bot_db.py`:
       - `test_create_job` — creates a job record
       - `test_update_job_status` — status transitions work
       - `test_get_queued_jobs_count` — counts pending jobs
       - `test_get_user_jobs` — returns jobs for a user
  </action>
  <verify>uv run pytest tests/test_bot_queue.py tests/test_bot_db.py -v</verify>
  <done>All queue and DB tests pass, ≥10 new test cases</done>
</task>

## Success Criteria
- [ ] Pipeline runs end-to-end from queue worker (ingest → architect → write → assess → package)
- [ ] Architect auto-approves structure (no interactive prompt)
- [ ] TelegramReporter sends stage progress to user's chat
- [ ] Telegram edit throttling prevents rate-limit errors
- [ ] ZIP file sent to user via `bot.send_document()` on success
- [ ] Error messages sent to user on failure
- [ ] Temp upload files cleaned up after job completion
- [ ] Unit tests pass for queue, reporter, and DB operations
