---
phase: 9
plan: 3
wave: 2
---

# Plan 9.3: Tests & Regression Verification

## Objective
Write focused tests for Phase 9 changes (JobTracker, cancellation, new DB queries, admin dashboard handlers) and run the full regression suite.

## Context
- `src/scorm_agents/bot/job_tracker.py` — JobTracker (from Plan 9.1)
- `src/scorm_agents/bot/pipeline_runner.py` — modified TelegramReporter + cancellation (Plan 9.1)
- `src/scorm_agents/bot/queue.py` — modified with cancel support (Plan 9.1)
- `src/scorm_agents/bot/db.py` — new queries (Plan 9.1)
- `src/scorm_agents/bot/handlers/admin.py` — new handlers (Plan 9.2)
- `tests/test_bot_handlers.py` — existing handler tests
- `tests/test_bot_db.py` — existing DB tests
- `tests/test_bot_queue.py` — existing queue tests

## Tasks

<task type="auto">
  <name>Write Phase 9 test suite</name>
  <files>tests/test_phase9_dashboard.py (NEW)</files>
  <action>
    Create `tests/test_phase9_dashboard.py` with the following test cases:

    **JobTracker tests:**
    1. `test_job_tracker_singleton` — `JobTracker.get()` returns same instance
    2. `test_job_tracker_update_started` — update with "started" event sets current_stage
    3. `test_job_tracker_update_completed` — update with "completed" event moves to stages_done
    4. `test_job_tracker_update_error` — update with "error" event sets error field
    5. `test_job_tracker_remove` — remove clears entry
    6. `test_job_tracker_get_all_active` — returns all tracked entries
    7. `test_job_tracker_cleanup_stale` — entries older than max_age are removed
    
    **Cancellation tests:**
    8. `test_job_queue_cancel_requested` — `request_cancel(job_id)` adds to set
    9. `test_job_cancelled_error_class` — `JobCancelledError` is importable and subclass of Exception

    **DB query tests (use in-memory aiosqlite):**
    10. `test_get_all_active_jobs` — returns only queued/processing jobs, ordered by created_at
    11. `test_get_job_with_user` — returns (Job, User) tuple with correct data
    12. `test_get_failed_jobs` — returns only failed jobs, newest first, respects limit

    **Admin handler structure tests:**
    13. `test_admin_panel_keyboard_has_queue_button` — keyboard has "📡 Очередь" button
    14. `test_admin_panel_keyboard_button_count` — verify total button count (now 5)
    
    Follow existing test patterns:
    - Use `pytest.mark.asyncio` for async tests
    - Use `aiosqlite.connect(":memory:")` for DB tests with `init_db` call
    - Use `unittest.mock.MagicMock` for Telegram objects
    - Import verification — ensure all new modules are importable
  </action>
  <verify>uv run pytest tests/test_phase9_dashboard.py -v</verify>
  <done>All Phase 9-specific tests pass.</done>
</task>

<task type="auto">
  <name>Run full regression suite</name>
  <files>(no files modified)</files>
  <action>
    Run the complete test suite to verify no regressions:
    ```bash
    uv run pytest tests/ -v --tb=short
    ```
    
    Expected: all tests pass (113+ from previous phases + new Phase 9 tests).
    
    If any pre-existing tests fail on the admin keyboard (e.g., `test_main_menu_keyboard_buttons` or handler count tests), update them to reflect the new button layout. The admin panel keyboard test in particular may need updating since we're adding the "📡 Очередь" button.
    
    Note: `test_e2e_pipeline.py` has 1 known pre-existing failure — ignore it.
  </action>
  <verify>uv run pytest tests/ -v --tb=short 2>&1 | tail -20</verify>
  <done>All tests pass (excluding known e2e failure). Zero regressions from Phase 9 changes.</done>
</task>

## Success Criteria
- [ ] All 14+ Phase 9 tests pass
- [ ] Full regression suite passes (zero new failures)
- [ ] No import errors from new modules
