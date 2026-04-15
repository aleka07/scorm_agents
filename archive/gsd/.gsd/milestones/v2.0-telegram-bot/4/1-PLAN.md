---
phase: 4
plan: 1
wave: 1
---

# Plan 4.1: Free-Tier Gating & Course Record Creation

## Objective
Gate the upload flow behind free-tier limits — check if the user has exhausted their free runs BEFORE accepting documents. When the pipeline completes successfully, create a `courses` record and increment `free_runs_used`. This prevents wasted pipeline runs and ensures accurate tracking.

## Context
- .gsd/SPEC.md
- src/scorm_agents/bot/handlers/upload.py
- src/scorm_agents/bot/pipeline_runner.py
- src/scorm_agents/bot/db.py
- src/scorm_agents/bot/config.py (BotSettings.max_free_runs)
- src/scorm_agents/bot/keyboards.py

## Tasks

<task type="auto">
  <name>Add free-tier check to upload flow entry point</name>
  <files>src/scorm_agents/bot/handlers/upload.py</files>
  <action>
    In `cb_start_upload()` (the `create_course` callback handler):
    1. Load DB from `callback.bot.__dict__["_dp_db"]`
    2. Load `BotSettings` via `get_bot_settings()`
    3. Call `get_free_runs_used(db, user.id)`
    4. If `free_runs_used >= bot_settings.max_free_runs`:
       - Send a message with contact info instead of starting upload
       - Use a "contact us" message with phone/email
       - Include a keyboard button to go back to menu
       - Return early (do NOT set upload state)
    5. Otherwise proceed with existing upload flow
    
    Import additions: `get_free_runs_used` from `db.py`, `get_bot_settings` from `config.py`
    
    Why: Prevents wasting pipeline resources on users who've hit the limit.
  </action>
  <verify>uv run pytest tests/test_bot_handlers.py -v</verify>
  <done>Free-tier check gating exists in cb_start_upload; blocked users see contact info instead of upload prompt</done>
</task>

<task type="auto">
  <name>Create course record on pipeline completion & increment free_runs_used</name>
  <files>src/scorm_agents/bot/pipeline_runner.py, src/scorm_agents/bot/db.py</files>
  <action>
    In `run_pipeline_job()`, after the ZIP is delivered successfully (after `send_document`):
    1. Call `create_course(db, job.user_id, structure.title)` to create a course record
    2. Call `update_course_status(db, course.id, "completed", zip_path=str(zip_path))`
    3. Call `increment_free_runs_used(db, job.user_id)` (new function)
    
    In `db.py`, add:
    - `increment_free_runs_used(db, user_id)`: executes `UPDATE users SET free_runs_used = free_runs_used + 1 WHERE id = ?`
    
    Why: Currently no course record is created and free_runs_used is never incremented. The existing `get_free_runs_used()` counts completed courses, but `free_runs_used` on the users table is also tracked — keep both in sync.
    
    IMPORTANT: Do NOT create a course record on failure. Only on successful completion.
  </action>
  <verify>uv run pytest tests/test_bot_db.py -v</verify>
  <done>Successful pipeline job creates a course record with status "completed" and increments free_runs_used counter on users table</done>
</task>

## Success Criteria
- [ ] Users at free-tier limit see "contact us" instead of upload prompt
- [ ] Successful pipeline runs create a course record in the courses table
- [ ] free_runs_used counter is incremented after successful completion
- [ ] Existing upload and pipeline flows unchanged for users under the limit
