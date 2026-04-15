---
phase: 8
plan: 1
wave: 1
---

# Plan 8.1: Persistent Uploads DB + Global Command Breakout

## Objective
Add the `pending_uploads` table to SQLite so uploaded files survive navigation/state changes. Create a global commands router with `StateFilter("*")` that handles `/start`, `/menu`, `/help`, `/admin` regardless of current FSM state — fixing the bug where commands are swallowed by the upload handler's `on_non_document` catch-all.

## Context
- .gsd/SPEC.md
- .gsd/phases/8/RESEARCH.md
- src/scorm_agents/bot/db.py
- src/scorm_agents/bot/models.py
- src/scorm_agents/bot/main.py
- src/scorm_agents/bot/handlers/commands.py
- src/scorm_agents/bot/handlers/upload.py
- src/scorm_agents/bot/states.py

## Tasks

<task type="auto">
  <name>Add PendingUpload model + DB schema + CRUD functions</name>
  <files>
    src/scorm_agents/bot/models.py
    src/scorm_agents/bot/db.py
  </files>
  <action>
    1. In `models.py`, add a `PendingUpload` Pydantic model:
       - `id: int` (autoincrement PK)
       - `user_id: int` (references users.id)
       - `file_name: str`
       - `file_path: str`
       - `uploaded_at: datetime`
    
    2. In `db.py`:
       a. Add `pending_uploads` table to `_SCHEMA`:
          ```sql
          CREATE TABLE IF NOT EXISTS pending_uploads (
              id        INTEGER PRIMARY KEY AUTOINCREMENT,
              user_id   INTEGER NOT NULL REFERENCES users(id),
              file_name TEXT NOT NULL,
              file_path TEXT NOT NULL,
              uploaded_at TEXT NOT NULL
          );
          CREATE INDEX IF NOT EXISTS idx_pending_uploads_user ON pending_uploads(user_id);
          ```
       b. Add `_row_to_pending_upload()` helper
       c. Add CRUD functions:
          - `add_pending_upload(db, user_id, file_name, file_path) → PendingUpload`
          - `get_pending_uploads(db, user_id) → list[PendingUpload]`
          - `delete_pending_upload(db, upload_id, user_id) → bool` (returns True if deleted)
          - `clear_pending_uploads(db, user_id) → None` (for cleanup after job creation)
       d. Import `PendingUpload` from models
    
    - Follow existing patterns: `_now_iso()`, `await db.commit()`, `_row_to_*` helpers
    - Do NOT delete physical files in DB functions — that's the handler's job
  </action>
  <verify>uv run python -c "from scorm_agents.bot.db import add_pending_upload, get_pending_uploads, delete_pending_upload, clear_pending_uploads; print('imports OK')"</verify>
  <done>PendingUpload model exists. All 4 CRUD functions import successfully. Schema includes pending_uploads table.</done>
</task>

<task type="auto">
  <name>Create global commands router with StateFilter("*")</name>
  <files>
    src/scorm_agents/bot/handlers/global_commands.py [NEW]
    src/scorm_agents/bot/main.py
    src/scorm_agents/bot/handlers/commands.py
  </files>
  <action>
    1. Create NEW file `src/scorm_agents/bot/handlers/global_commands.py`:
       - Import `StateFilter` from `aiogram.fsm.state`, `Command` from `aiogram.filters`
       - Create `global_commands_router = Router(name="global_commands")`
       - Add handlers:
         a. `/start` with `StateFilter("*")` — clears FSM state, shows welcome/menu
         b. `/menu` with `StateFilter("*")` — clears FSM state, shows main menu keyboard
         c. `/help` with `StateFilter("*")` — clears FSM state, shows help text
       - Each handler calls `await state.clear()` THEN performs the normal action
       - Reuse `_HELP_TEXT` by importing from `commands.py`, or duplicate if circular
       - `/admin` stays in `admin_router` — it already has `AdminFilter` and is only for admins

    2. In `main.py`:
       - Import `global_commands_router`
       - Register it FIRST: `dp.include_router(global_commands_router)` — BEFORE registration, upload, admin, commands
       - Comment explaining this is for command breakout from any FSM state

    3. In `commands.py`:
       - REMOVE the `Command("menu")` and `Command("help")` handlers (now in global router)
       - Keep ALL callback handlers (`cb_my_courses`, `cb_download_course`, `cb_back_menu`, `cb_help`)
       - Keep `_HELP_TEXT`, `_STATUS_EMOJI`, `_STATUS_LABEL` as they may be imported
    
    - Do NOT touch the `/admin` command — it needs AdminFilter gating which stays in admin_router
    - The `on_non_document` handler in upload.py catches text during UploadStates.collecting.
      Now that global commands router is registered FIRST with StateFilter("*"), commands will be
      handled there, not by on_non_document. No changes to upload.py needed for this.
  </action>
  <verify>uv run python -c "from scorm_agents.bot.handlers.global_commands import global_commands_router; print('global router OK')"</verify>
  <done>Global commands router exists with /start, /menu, /help handlers using StateFilter("*"). Router registered first in main.py. Commands break out of UploadStates.collecting.</done>
</task>

## Success Criteria
- [ ] `pending_uploads` table created on DB init
- [ ] 4 CRUD functions work: add, get, delete, clear
- [ ] `/menu`, `/help`, `/start` work from any FSM state (including UploadStates.collecting)
- [ ] Existing handler callbacks still work (they're in commands_router, admin_router)
- [ ] All existing tests pass
