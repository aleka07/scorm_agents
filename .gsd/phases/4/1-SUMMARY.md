# Plan 4.1 Summary: Free-Tier Gating & Course Record Creation

## Completed Tasks

### Task 1: Free-tier check in upload flow
- Added `get_free_runs_used` + `get_bot_settings` check to `cb_start_upload()`
- Users at limit see "Лимит бесплатных курсов исчерпан" with contact info (phone/email)
- Blocked users get main menu keyboard to navigate elsewhere

### Task 2: Course record on pipeline completion
- Added `increment_free_runs_used()` to `db.py`
- After successful ZIP delivery: creates course record, marks completed, increments counter
- Only increments on success (not on failures)

## Files Modified
- `src/scorm_agents/bot/handlers/upload.py` — free-tier gating
- `src/scorm_agents/bot/db.py` — increment_free_runs_used()
- `src/scorm_agents/bot/pipeline_runner.py` — course record creation

## Verification
- 22/22 tests pass
- All imports verified clean
