## Phase 8 Summaries

### Plan 8.1: Persistent Uploads DB + Global Command Breakout
- Added `PendingUpload` model to `models.py`
- Added `pending_uploads` table schema + index to `db.py`
- Added 4 CRUD functions: `add_pending_upload`, `get_pending_uploads`, `delete_pending_upload`, `clear_pending_uploads`
- Created `global_commands.py` with `/start`, `/menu`, `/help` handlers using `any_state`
- Registered `global_commands_router` FIRST in dispatcher (before all other routers)
- Removed `/menu` and `/help` from `commands.py` (moved to global)

### Plan 8.2: Upload Flow Rewrite
- Complete rewrite of `upload.py` to use `pending_uploads` DB instead of FSMContext
- Stable per-user upload directories (`./data/uploads/{user_id}/`)
- File list display after each upload
- Two-step delete UI: `🗑 Удалить файл` → file picker → individual delete
- `🏠 Меню` button on upload keyboard (returns to menu, keeps files)
- `upload_cancel` preserves pending files for later

### Plan 8.3: Admin Menu Buttons + Tests
- Added `🏠 Меню` button to admin panel root keyboard
- Added `🏠 Меню` button to all admin sub-screens (users, stats, logs)
- Created `test_phase8_navigation.py` with 9 tests
- Fixed 2 integration tests in `test_integration_upload.py` to use new DB pattern
- Full regression: 108 passed, 0 failed
