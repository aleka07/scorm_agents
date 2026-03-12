---
phase: 5-hotfix
plan: 2
wave: 1
---

# Plan 5-hotfix.2: Fix Edit-in-Place Creating New Messages

## Objective
Fix the bug where pressing "Создать курс" (or any inline button) creates a NEW message
instead of editing in-place. Root cause: when `edit_text` is called with identical text,
Telegram raises `TelegramBadRequest("message is not modified")`. The bare `except Exception`
fallback then calls `answer()` which creates a new message.

Fix: catch `TelegramBadRequest` specifically and silently ignore "not modified" errors.
Only fall back to `answer()` for genuine errors (message deleted, too old, etc.).

## Context
- src/scorm_agents/bot/handlers/commands.py — cb_my_courses, cb_back_menu, cb_help, cb_download_course
- src/scorm_agents/bot/handlers/upload.py — cb_start_upload, cb_upload_done
- tests/test_bot_handlers.py

## Tasks

<task type="auto">
  <name>Replace bare except with TelegramBadRequest handling</name>
  <files>
    src/scorm_agents/bot/handlers/commands.py
    src/scorm_agents/bot/handlers/upload.py
  </files>
  <action>
    In BOTH files, apply the same pattern to every `try: edit_text / except: answer()` block:

    1. Import at the top of each file:
       ```python
       from aiogram.exceptions import TelegramBadRequest
       ```

    2. Replace every instance of this pattern:
       ```python
       try:
           await callback.message.edit_text(...)
       except Exception:
           await callback.message.answer(...)
       ```
       With:
       ```python
       try:
           await callback.message.edit_text(...)
       except TelegramBadRequest as e:
           if "message is not modified" not in str(e):
               await callback.message.answer(...)
       except Exception:
           await callback.message.answer(...)
       ```

    This means:
    - "message is not modified" → silently ignored (content already correct)
    - Other TelegramBadRequest (deleted message, etc.) → falls back to answer()
    - Other exceptions → falls back to answer()

    Apply this to ALL try/except blocks in both files. Count them:
    - **commands.py**: cb_my_courses (4 blocks), cb_download_course (3 blocks), cb_back_menu (1), cb_help (1) = ~9 blocks
    - **upload.py**: cb_start_upload (2 blocks), cb_upload_done (3 blocks) = ~5 blocks
  </action>
  <verify>uv run pytest tests/ -v</verify>
  <done>Pressing the same button twice never creates a new message; all tests pass</done>
</task>

## Success Criteria
- [ ] Pressing "Создать курс" multiple times on the limit message does NOT spawn new messages
- [ ] Pressing "Мои курсы" or "Помощь" repeatedly does NOT spawn new messages
- [ ] Genuine edit failures (deleted message) still fall back to answer()
- [ ] All tests pass
