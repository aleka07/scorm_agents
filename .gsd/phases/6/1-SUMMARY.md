# Plan 6.1 Summary: Bot Integration Tests

## Completed Tasks

### 1. Test fixtures and helpers (conftest.py)
- Created `tests/conftest.py` with fixtures: `db`, `mock_bot`, `fsm_state`, `job_queue`
- Factory functions: `make_message()`, `make_contact_message()`, `make_callback()`
- Helper: `create_registered_user()` for bypassing registration in other tests

### 2. Registration flow integration tests (5 scenarios)
- **test_new_user_start** — User created in DB, welcome + contact keyboard shown, FSM set
- **test_contact_sharing** — Phone saved, registration complete, main menu shown, FSM cleared
- **test_returning_user_start** — Welcome back + menu, no contact request
- **test_wrong_contact** — Warning message, phone NOT saved
- **test_non_contact_during_registration** — Reminder to share contact

### 3. Upload + queue flow integration tests (6 scenarios)
- **test_free_tier_allowed** — Upload instructions shown, FSM → collecting
- **test_free_tier_blocked** — "Contact us" shown, FSM NOT set
- **test_document_upload** — File downloaded, FSM data updated, confirmation
- **test_invalid_file_type** — .txt rejected, file NOT downloaded
- **test_upload_done_enqueues_job** — Job in DB (queued), confirmation sent, FSM cleared
- **test_admin_bypasses_free_tier** — Admin can upload despite exhausted limit

## Verification
```
uv run pytest tests/test_integration_registration.py tests/test_integration_upload.py -v
# 11 passed
```
