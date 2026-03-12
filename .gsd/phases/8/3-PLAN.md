---
phase: 8
plan: 3
wave: 2
---

# Plan 8.3: Menu Buttons on All Screens + Phase 8 Tests

## Objective
Add `🏠 Меню` button to admin panel root and admin sub-screens. Write tests for all Phase 8 changes: pending_uploads CRUD, global command breakout, upload flow persistence, and file delete UI.

## Context
- .gsd/phases/8/RESEARCH.md
- .gsd/phases/8/1-PLAN.md
- .gsd/phases/8/2-PLAN.md
- src/scorm_agents/bot/handlers/admin.py
- src/scorm_agents/bot/handlers/commands.py
- tests/test_bot_db.py
- tests/test_bot_handlers.py

## Tasks

<task type="auto">
  <name>Add 🏠 Меню button to admin panel</name>
  <files>
    src/scorm_agents/bot/handlers/admin.py
  </files>
  <action>
    1. In `_admin_panel_keyboard()`:
       - Add a last row: `🏠 Меню` with callback_data `back_menu`
       - This reuses the existing `cb_back_menu` handler in commands.py

    2. In `cb_admin_users`, `cb_admin_stats`, `cb_admin_logs`:
       - Each already has a `◀️ Админ-панель` back button
       - Add `🏠 Меню` button as an additional row in each back keyboard
       - callback_data: `back_menu` (reuses existing handler)

    - Do NOT change AdminFilter or admin routing — only keyboard composition
    - Keep `◀️ Админ-панель` buttons — they navigate UP within admin, `🏠 Меню` escapes entirely
  </action>
  <verify>uv run python -c "from scorm_agents.bot.handlers.admin import _admin_panel_keyboard; kb = _admin_panel_keyboard(); assert any('Меню' in b.text for row in kb.inline_keyboard for b in row); print('admin menu button OK')"</verify>
  <done>Admin panel root and all sub-screens have 🏠 Меню button.</done>
</task>

<task type="auto">
  <name>Write Phase 8 test suite</name>
  <files>
    tests/test_phase8_navigation.py [NEW]
  </files>
  <action>
    Create `tests/test_phase8_navigation.py` with:

    1. **DB tests** (use in-memory SQLite via `init_db(":memory:")`):
       - `test_add_and_get_pending_uploads` — add 2 files, verify list returns both
       - `test_delete_pending_upload` — add file, delete it, verify gone
       - `test_delete_pending_upload_wrong_user` — verify user can only delete own files
       - `test_clear_pending_uploads` — add files, clear, verify empty
    
    2. **Global commands router tests** (mock handlers):
       - `test_global_router_has_start_menu_help` — verify router has handlers for /start, /menu, /help
       - `test_global_router_registered_first` — import main.py and verify global_commands_router would be first
    
    3. **Upload keyboard tests**:
       - `test_upload_keyboard_has_menu_button` — verify 🏠 Меню button present
       - `test_upload_keyboard_has_delete_button` — verify 🗑 button present when files > 0
    
    4. **Admin keyboard tests**:
       - `test_admin_panel_has_menu_button` — verify 🏠 Меню in admin panel keyboard
    
    - Follow existing test patterns: `@pytest.mark.asyncio`, `aiosqlite`, `init_db(":memory:")`
    - Import actual functions, not mocks, for DB tests
  </action>
  <verify>uv run pytest tests/test_phase8_navigation.py -v</verify>
  <done>All Phase 8 tests pass. Coverage for pending_uploads CRUD, global router, upload keyboard, admin keyboard.</done>
</task>

<task type="auto">
  <name>Full regression test run</name>
  <files>
    (no files modified — verification only)
  </files>
  <action>
    Run the full test suite to confirm no regressions from Phase 8 changes:
    ```bash
    uv run pytest tests/ -v --tb=short
    ```
    Fix any failures introduced by Phase 8 changes.
  </action>
  <verify>uv run pytest tests/ -v --tb=short</verify>
  <done>All tests pass (existing + new Phase 8 tests). Zero regressions.</done>
</task>

## Success Criteria
- [ ] Admin panel root has 🏠 Меню button
- [ ] Admin sub-screens all have 🏠 Меню button
- [ ] New test file with ≥8 test cases passes
- [ ] Full regression suite passes (100% of existing tests)
