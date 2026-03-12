---
phase: 5-hotfix
plan: 1
wave: 1
---

# Plan 5-hotfix.1: Admin Bypass & Limit Reset

## Objective
Fix two admin-related bugs: admins are blocked by the free-tier limit (they shouldn't be),
and admins need the ability to reset free-tier limits for individual users from the admin panel.
Also update the contact info to use `@alikhan_amirkhan` Telegram handle.

## Context
- src/scorm_agents/bot/handlers/upload.py — `cb_start_upload` free-tier gating
- src/scorm_agents/bot/handlers/admin.py — admin panel callbacks
- src/scorm_agents/bot/db.py — user DB functions
- src/scorm_agents/bot/config.py — `get_bot_settings()`, `admin_ids`
- tests/test_bot_db.py — DB test patterns
- tests/test_bot_handlers.py — handler test patterns

## Tasks

<task type="auto">
  <name>Admin bypass free-tier + update contacts</name>
  <files>
    src/scorm_agents/bot/handlers/upload.py
  </files>
  <action>
    1. In `cb_start_upload`, BEFORE the free-tier check (line ~58-80), add an admin bypass:
       ```python
       from scorm_agents.bot.handlers.admin import _get_admin_ids
       
       is_admin = callback.from_user.id in _get_admin_ids()
       ```
       Then wrap the free-tier gating block with `if not is_admin:` so admins skip it entirely.

    2. Update the contact info in the free-tier limit message (line ~62-69):
       Replace:
       ```
       📞 +7 (777) 123-45-67
       📧 info@digitalegiz.kz
       ```
       With:
       ```
       📱 Telegram: @alikhan_amirkhan
       ```
       Remove the fake phone and email lines.
  </action>
  <verify>uv run pytest tests/test_bot_handlers.py tests/test_bot_db.py -v</verify>
  <done>Admin users skip free-tier check; contact info shows @alikhan_amirkhan</done>
</task>

<task type="auto">
  <name>Admin reset user limits from panel</name>
  <files>
    src/scorm_agents/bot/db.py
    src/scorm_agents/bot/handlers/admin.py
    tests/test_bot_db.py
  </files>
  <action>
    1. **db.py** — Add `reset_free_runs(db, user_id)`:
       ```python
       async def reset_free_runs(db: aiosqlite.Connection, user_id: int) -> None:
           """Reset free_runs_used to 0 for a user."""
           await db.execute("UPDATE users SET free_runs_used = 0 WHERE id = ?", (user_id,))
           await db.commit()
       ```

    2. **admin.py** — Modify `cb_admin_users` to add per-user reset buttons:
       - For each user in the list, add an inline button:
         `🔄 Сбросить: {user.full_name[:20]}` with callback_data `admin_reset_{user.id}`
       - Keep the "◀️ Админ-панель" back button at the bottom.

    3. **admin.py** — Add new callback handler `cb_admin_reset_user`:
       - Match `F.data.startswith("admin_reset_")` 
       - Extract user_id from callback_data
       - Call `reset_free_runs(db, user_id)`
       - Answer with toast "✅ Лимит сброшен"
       - Then call `cb_admin_users` to refresh the user list (or just re-render inline)

    4. **tests/test_bot_db.py** — Add `test_reset_free_runs`:
       - Create user, increment free_runs_used, call reset_free_runs, assert it's 0
  </action>
  <verify>uv run pytest tests/test_bot_db.py tests/test_bot_handlers.py -v</verify>
  <done>Admin panel shows reset buttons per user; tapping resets their free_runs_used to 0; test passes</done>
</task>

## Success Criteria
- [ ] Admin users can press "Создать курс" without hitting free-tier limit
- [ ] Admin panel user list has per-user "Сбросить лимит" buttons
- [ ] Tapping reset zeroes the user's free_runs_used
- [ ] Contact info shows @alikhan_amirkhan
- [ ] All tests pass
