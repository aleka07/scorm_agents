---
phase: 8-hotfix
plan: 2
wave: 2
---

# Plan 8-hotfix.2: Tests + Regression Verification

## Objective
Write targeted tests for all three hotfixes and run the full regression suite to verify nothing is broken.

## Context
- .gsd/phases/8-hotfix/1-PLAN.md
- tests/test_phase8_navigation.py (existing Phase 8 tests — pattern to follow)
- tests/conftest.py
- src/scorm_agents/ingestion/converter.py
- src/scorm_agents/bot/db.py
- src/scorm_agents/bot/keyboards.py
- src/scorm_agents/bot/handlers/commands.py

## Tasks

<task type="auto">
  <name>Write Phase 8-hotfix test suite</name>
  <files>tests/test_phase8_hotfix.py</files>
  <action>
    Create `tests/test_phase8_hotfix.py` with these tests:

    **1. test_discover_documents_non_recursive** — Create a tmpdir with `doc.pdf` at top level and `sub/stale.pdf` in a subdirectory. Call `discover_documents(tmpdir)`. Assert only `doc.pdf` is returned, not `sub/stale.pdf`.

    **2. test_get_user_active_jobs_returns_active** — Create a user and a job with status `processing`. Call `get_user_active_jobs(db, user_id)`. Assert 1 active job returned.

    **3. test_get_user_active_jobs_excludes_completed** — Create a user with jobs in `completed` and `failed` statuses. Call `get_user_active_jobs(db, user_id)`. Assert 0 active jobs returned.

    **4. test_main_menu_has_close_button** — Import `main_menu_keyboard`, build it, assert `❌ Закрыть` button exists with `callback_data="close_menu"`.

    **5. test_close_menu_handler_registered** — Import `cmd_router` from `commands.py`, verify a handler with callback `cb_close_menu` is registered.

    Follow the existing `test_phase8_navigation.py` pattern for DB fixture and assertions.

    - What to avoid: Do NOT import or mock Telegram internals beyond what's needed. Keep tests simple — DB + function calls.
  </action>
  <verify>cd /home/gx10-5/projects/scorm_agents && uv run python -m pytest tests/test_phase8_hotfix.py -v</verify>
  <done>All 5 tests pass.</done>
</task>

<task type="auto">
  <name>Full regression suite</name>
  <files>tests/</files>
  <action>
    Run the full test suite:
    ```bash
    cd /home/gx10-5/projects/scorm_agents && uv run python -m pytest tests/ -v --tb=short
    ```

    All 109+ existing tests must pass. Zero failures, zero errors.

    If any test fails, diagnose and fix the issue before proceeding.
  </action>
  <verify>cd /home/gx10-5/projects/scorm_agents && uv run python -m pytest tests/ -v --tb=short 2>&1 | tail -5</verify>
  <done>All tests pass (109 existing + 5 new = 114+ total). Zero failures.</done>
</task>

## Success Criteria
- [ ] `test_phase8_hotfix.py` contains 5 tests, all passing
- [ ] Full regression suite passes with zero failures
- [ ] No new warnings or deprecation issues introduced
