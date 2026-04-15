---
phase: 5-hotfix
plan: 1
wave: 1
---

# Summary 5-hotfix.1: Admin Bypass & Limit Reset

## What Was Done

### Task 1: Admin bypass free-tier + update contacts
- **upload.py**: Added admin bypass — admins skip free-tier gating entirely via `_get_admin_ids()` check
- **upload.py**: Replaced fake phone/email contact info with `📱 Telegram: @alikhan_amirkhan`

### Task 2: Admin reset user limits from panel
- **db.py**: Added `reset_free_runs(db, user_id)` function — sets `free_runs_used` to 0
- **admin.py**: User list now shows per-user `🔄 Сбросить: {name}` inline buttons
- **admin.py**: Added `cb_admin_reset_user` callback handler — extracts user_id, resets limit, shows toast, refreshes list
- **test_bot_db.py**: Added `test_reset_free_runs` — creates user, increments twice, resets, asserts 0

## Verification
- `uv run pytest tests/test_bot_db.py tests/test_bot_handlers.py -v` — 19/19 passed
