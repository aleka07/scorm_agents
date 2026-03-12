---
phase: 6
plan: 2
wave: 1
---

# Plan 6.2: Edge Cases, Concurrency & Pipeline Runner Tests

## Objective
Cover critical edge cases and failure modes that can occur in production: Telegram file size limits, malformed documents, pipeline failures, concurrent queue processing, and admin panel operations. These tests bridge the gap between the unit tests and the live E2E pipeline test.

## Context
- `src/scorm_agents/bot/pipeline_runner.py` — run_pipeline_job, TelegramReporter
- `src/scorm_agents/bot/queue.py` — JobQueue
- `src/scorm_agents/bot/handlers/commands.py` — my_courses, download_course
- `src/scorm_agents/bot/handlers/admin.py` — admin commands
- `tests/test_bot_queue.py` — existing queue tests
- `tests/test_bot_db.py` — existing DB tests

## Tasks

<task type="auto">
  <name>Edge case and failure mode tests</name>
  <files>tests/test_edge_cases.py</files>
  <action>
    Test boundary conditions that can crash the bot in production:
    
    1. **Large file rejection** — Document exceeding 20MB limit. Verify:
       - User gets clear error message about file size
       - Upload state preserved (can still add other files)
    
    2. **Pipeline failure handling** — Mock `run_pipeline_job` to raise an exception. Verify:
       - Job status set to "failed" with error message in DB
       - User notified of failure
       - Queue continues processing next job (not blocked)
    
    3. **Empty upload (no files)** — Press "done" without uploading any files. Verify:
       - Error message shown
       - User stays in upload state or returns to menu
    
    4. **Download non-existent course** — Call `cb_download_course` with invalid course ID. Verify:
       - Error message shown, no crash
    
    5. **Download course whose ZIP is deleted** — Course record exists but zip_path file missing. Verify:
       - Graceful error message
    
    6. **Telegram file size limit for delivery** (>50MB ZIP). Mock a completed course with large ZIP. Verify:
       - Bot handles the TelegramBadRequest gracefully
       - User gets a helpful message
    
    7. **TelegramBadRequest "message is not modified"** — Verify the edit-in-place fix handles this gracefully (tests the hotfix from Phase 5-hotfix).
  </action>
  <verify>uv run pytest tests/test_edge_cases.py -v</verify>
  <done>All 7 edge case tests pass; no unhandled exceptions</done>
</task>

<task type="auto">
  <name>Concurrent queue and admin panel tests</name>
  <files>tests/test_concurrency.py</files>
  <action>
    Test multi-user scenarios and admin operations:
    
    1. **Multiple users enqueue concurrently** — 3 users each enqueue a job simultaneously. Verify:
       - All 3 jobs created in DB with sequential IDs
       - Queue sizes reported correctly (1, 2, 3)
       - Jobs execute sequentially (not in parallel)
    
    2. **Queue position tracking** — Enqueue 3 jobs, process them one by one. Verify:
       - Each user sees correct queue position
       - Jobs start in FIFO order
    
    3. **Admin user listing** — Create multiple users, call admin list. Verify:
       - All users shown with correct stats
    
    4. **Admin usage stats** — Create mixed completed/failed jobs. Verify:
       - Stats aggregation is accurate
       - Average completion time calculated correctly
    
    5. **Admin reset free tier** — Reset a user's free_runs_used. Verify:
       - Counter reset to 0
       - User can create courses again
  </action>
  <verify>uv run pytest tests/test_concurrency.py -v</verify>
  <done>All 5 concurrency/admin tests pass; sequential processing verified</done>
</task>

## Success Criteria
- [ ] 7 edge case tests cover all critical failure modes
- [ ] 5 concurrency/admin tests verify multi-user behavior
- [ ] All tests run in < 10 seconds (no live infrastructure needed)
- [ ] Total test count reaches 40+ across all files
- [ ] `uv run pytest -v` — all green
