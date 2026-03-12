---
phase: 6
plan: 1
wave: 1
---

# Plan 6.1: Bot Integration Tests (Handler-Level E2E)

## Objective
Create comprehensive integration tests that exercise the aiogram handler chain end-to-end using mocked Telegram API but real DB, FSM, and router wiring. This fills the gap between the existing unit tests (which test individual functions in isolation) and the live bot — giving us confidence that the full flow (registration → upload → queue → delivery) works correctly without needing a real Telegram server.

## Context
- `.gsd/SPEC.md`
- `src/scorm_agents/bot/main.py` — router wiring & dispatcher setup
- `src/scorm_agents/bot/handlers/registration.py` — /start + contact flow
- `src/scorm_agents/bot/handlers/upload.py` — document upload + job enqueue
- `src/scorm_agents/bot/handlers/commands.py` — /menu, /help, my_courses, download
- `src/scorm_agents/bot/handlers/admin.py` — admin commands
- `src/scorm_agents/bot/handlers/conversation.py` — LLM free-text
- `src/scorm_agents/bot/db.py` — database layer
- `src/scorm_agents/bot/queue.py` — job queue
- `tests/test_bot_handlers.py` — existing structural tests
- `tests/test_bot_db.py` — existing DB tests

## Tasks

<task type="auto">
  <name>Create test fixtures and helpers (conftest.py)</name>
  <files>tests/conftest.py</files>
  <action>
    Create a shared `conftest.py` with fixtures for:
    - `db` — temp SQLite database (async, auto-init schema)
    - `mock_bot` — `AsyncMock` of `aiogram.Bot` with `_dp_db` and `_dp_queue` attrs
    - `dispatcher` — Real `aiogram.Dispatcher` with all routers wired (same order as `main.py`)
    - `make_message(text, user_id, full_name)` — factory to create mock `types.Message` objects with proper `from_user`, `chat`, `answer` etc.
    - `make_callback(data, user_id)` — factory for `types.CallbackQuery` with `answer()` and `message`
    - `registered_user(db)` — helper that creates a user with phone number already set (bypasses registration)
    
    Use `unittest.mock.AsyncMock` for bot/message methods. Keep it lightweight — NO dependency on aiogram's test utils (they don't exist for v3+ well). These are handler-level tests that call handler functions directly.
    
    Avoid: importing from test files into conftest (circular). Keep fixtures minimal.
  </action>
  <verify>uv run pytest tests/conftest.py --collect-only 2>&1 | grep -c "fixture"</verify>
  <done>conftest.py loads without import errors; fixtures are discoverable by pytest</done>
</task>

<task type="auto">
  <name>Registration flow integration test</name>
  <files>tests/test_integration_registration.py</files>
  <action>
    Test the full registration flow by calling handler functions directly with mock messages and real DB:
    
    1. **New user /start** — calls `cmd_start` with a mock message (no phone). Verify:
       - User created in DB
       - Response contains welcome text + contact keyboard request
       - FSM state set to `RegistrationStates.waiting_for_contact`
    
    2. **Contact sharing** — calls `handle_contact` with a mock contact message. Verify:
       - Phone saved in DB
       - Response contains registration complete text
       - `ReplyKeyboardRemove` sent
       - Main menu shown
       - FSM state cleared
    
    3. **Returning user /start** — calls `cmd_start` for a user with phone. Verify:
       - Welcome back text shown
       - Main menu keyboard shown
       - No contact request
    
    4. **Wrong contact** — Contact from different user_id. Verify warning message.
    
    5. **Non-contact message during registration** — Verify reminder message.
  </action>
  <verify>uv run pytest tests/test_integration_registration.py -v</verify>
  <done>All 5 registration flow tests pass; DB state verified at each step</done>
</task>

<task type="auto">
  <name>Upload and queue flow integration test</name>
  <files>tests/test_integration_upload.py</files>
  <action>
    Test the upload → queue flow by calling handler functions with mocked bot.download and real DB:
    
    1. **Free-tier gate — allowed** — User with 0 free_runs_used taps "create_course". Verify:
       - Upload instructions shown
       - FSM state set to `UploadStates.collecting`
    
    2. **Free-tier gate — blocked** — User with 1+ free_runs_used (non-admin). Verify:
       - "Contact us" message shown
       - No state change
    
    3. **Document upload** — Send a mock PDF document during collecting state. Verify:
       - File downloaded (mock bot.download_file)
       - File count incremented in FSM state data
       - Upload keyboard shown (more/done buttons)
    
    4. **Invalid file type** — Send a .txt file. Verify rejection message.
    
    5. **Upload done → job enqueued** — Press "done" button. Verify:
       - Job created in DB with status "queued"
       - Queue size returned
       - Confirmation message sent
       - FSM state cleared
    
    6. **Admin bypasses free-tier** — Admin user with 1+ runs can still upload. Verify access granted.
  </action>
  <verify>uv run pytest tests/test_integration_upload.py -v</verify>
  <done>All 6 upload/queue integration tests pass; DB and FSM state verified</done>
</task>

## Success Criteria
- [ ] `conftest.py` provides reusable fixtures for all integration tests
- [ ] Registration flow fully tested (5 scenarios)
- [ ] Upload + queue flow fully tested (6 scenarios)
- [ ] All existing 19 tests still pass
- [ ] `uv run pytest -v` shows 30+ tests passing
