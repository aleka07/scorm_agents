---
phase: 7
plan: 2
wave: 1
status: complete
---

# Summary 7.2: Safe Callback Answer + Docling Log Suppression

## What Was Done

1. **Created `safe_callback_answer()` utility** in `src/scorm_agents/bot/utils.py` — wraps `callback.answer()` to silently suppress stale "query is too old" errors while re-raising all other TelegramBadRequest errors.

2. **Applied to all handlers** — replaced every bare `callback.answer()` call across:
   - `upload.py` — 7 occurrences
   - `commands.py` — 11 occurrences (including text-bearing calls)
   - `admin.py` — 11 occurrences (including text-bearing calls)

3. **Added Docling log suppression** to `bot/main.py` — suppresses noisy loggers (`docling.pipeline`, `docling.document_converter`, `rapidocr_onnxruntime`, `rapidocr`, `httpx`, `httpcore`) to ERROR level at bot startup. Mirrors the pattern in `cli.py`.

## Files Changed
- `src/scorm_agents/bot/utils.py` [NEW] — safe_callback_answer utility
- `src/scorm_agents/bot/handlers/upload.py` — all callback.answer → safe_callback_answer
- `src/scorm_agents/bot/handlers/commands.py` — all callback.answer → safe_callback_answer
- `src/scorm_agents/bot/handlers/admin.py` — all callback.answer → safe_callback_answer
- `src/scorm_agents/bot/main.py` — log suppression block

## Verification
- Zero bare `callback.answer()` calls remain in handler files
- All existing tests pass
