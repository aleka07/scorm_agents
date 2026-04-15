---
phase: 7
plan: 2
wave: 1
---

# Plan 7.2: Safe Callback Answer Utility + Docling Log Suppression

## Objective
Add defense-in-depth for stale Telegram callback queries (which cause `TelegramBadRequest: query is too old`) and suppress noisy Docling INFO logs in the bot process.

## Context
- .gsd/phases/7/RESEARCH.md
- src/scorm_agents/bot/handlers/upload.py
- src/scorm_agents/bot/handlers/commands.py
- src/scorm_agents/bot/handlers/admin.py
- src/scorm_agents/bot/main.py
- src/scorm_agents/cli.py (reference for log suppression pattern)

## Tasks

<task type="auto">
  <name>Create safe_callback_answer utility and apply to all handlers</name>
  <files>
    src/scorm_agents/bot/utils.py [NEW]
    src/scorm_agents/bot/handlers/upload.py
    src/scorm_agents/bot/handlers/commands.py
    src/scorm_agents/bot/handlers/admin.py
  </files>
  <action>
    1. Create `src/scorm_agents/bot/utils.py` with:
       ```python
       """Bot utility functions."""
       import logging
       from aiogram import types
       from aiogram.exceptions import TelegramBadRequest
       
       logger = logging.getLogger(__name__)
       
       async def safe_callback_answer(
           callback: types.CallbackQuery,
           text: str = "",
           show_alert: bool = False,
       ) -> None:
           """Answer a callback query, suppressing 'query is too old' errors."""
           try:
               await callback.answer(text=text, show_alert=show_alert)
           except TelegramBadRequest as e:
               if "query is too old" in str(e):
                   logger.debug("Stale callback query (suppressed): %s", e)
               else:
                   raise
       ```
    2. In `upload.py`: Replace all bare `await callback.answer()` calls with `await safe_callback_answer(callback)`. Also replace `await callback.answer("📎 Отправьте следующий файл")` with `await safe_callback_answer(callback, "📎 Отправьте следующий файл")`. Import `safe_callback_answer` from `scorm_agents.bot.utils`.
    3. In `commands.py`: Replace all `await callback.answer()` (8 occurrences) with `await safe_callback_answer(callback)`. Add import.
    4. In `admin.py`: Replace all `await callback.answer()` (9 occurrences) with `await safe_callback_answer(callback)`. Replace `await callback.answer("❌ БД недоступна.")` and `await callback.answer("✅ Лимит сброшен")` and `await callback.answer("❌ Некорректный запрос")` with `await safe_callback_answer(callback, "...")`. Add import.
    
    Why NOT a blanket middleware approach: We want this to be explicit and visible in each handler, not hidden. The utility is minimal boilerplate but provides clear error handling at each call site.
  </action>
  <verify>uv run pytest tests/test_bot_handlers.py tests/test_integration_upload.py -v --no-header 2>&1 | head -30</verify>
  <done>All `callback.answer()` calls across upload.py, commands.py, and admin.py use `safe_callback_answer()`. New `utils.py` module exists with the utility function.</done>
</task>

<task type="auto">
  <name>Add Docling log suppression to bot startup</name>
  <files>src/scorm_agents/bot/main.py</files>
  <action>
    1. In `main()`, immediately after the `logging.basicConfig(...)` call (after line 35), add:
       ```python
       # Suppress noisy third-party loggers (mirrors cli.py pattern)
       for noisy_logger in [
           "docling.pipeline",
           "docling.document_converter",
           "rapidocr_onnxruntime",
           "rapidocr",
           "httpx",
           "httpcore",
       ]:
           logging.getLogger(noisy_logger).setLevel(logging.ERROR)
       ```
    2. This matches the suppression in `cli.py` (lines 52-61) for consistent behavior between CLI and bot.
  </action>
  <verify>grep -A8 "Suppress noisy" src/scorm_agents/bot/main.py</verify>
  <done>Bot startup suppresses noisy Docling/rapidocr/httpx loggers to ERROR level. Pattern matches cli.py.</done>
</task>

## Success Criteria
- [ ] `safe_callback_answer()` utility exists in `src/scorm_agents/bot/utils.py`
- [ ] All `callback.answer()` calls in upload.py, commands.py, admin.py use the utility
- [ ] Noisy Docling logs suppressed in bot startup
- [ ] All existing tests pass: `uv run pytest tests/ -v --no-header`
