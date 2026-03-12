---
phase: 5-hotfix
plan: 2
wave: 1
---

# Summary 5-hotfix.2: Fix Edit-in-Place Creating New Messages

## What Was Done

### Task 1: Replace bare except with TelegramBadRequest handling
- **commands.py**: Added `from aiogram.exceptions import TelegramBadRequest` import
  - Updated all 9 try/except blocks (cb_my_courses ×4, cb_download_course ×3, cb_back_menu ×1, cb_help ×1)
  - Pattern: `except TelegramBadRequest as e: if "message is not modified" not in str(e): answer()`
- **upload.py**: Added `from aiogram.exceptions import TelegramBadRequest` import
  - Updated all 5 try/except blocks (cb_start_upload ×2, cb_upload_done ×3)
  - Same pattern applied consistently

## Verification
- `uv run pytest tests/ -v` — all tests passed
