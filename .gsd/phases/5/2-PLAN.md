---
phase: 5
plan: 2
wave: 2
---

# Plan 5.2: UX Polish & Edge Case Handling

## Objective
Fix the chat clutter problem where every button press sends a NEW message
instead of editing in-place (like BotFather). Also fix TelegramReporter
race condition creating duplicate progress messages. Then harden error
handling across all handlers.

The core pattern change: `callback.message.answer()` → `callback.message.edit_text()`
for ALL inline callback handlers that display informational content.

## Context
- .gsd/SPEC.md
- src/scorm_agents/bot/handlers/commands.py — cb_my_courses, cb_back_menu, cb_help (all use answer())
- src/scorm_agents/bot/handlers/upload.py — cb_start_upload (uses answer())
- src/scorm_agents/bot/pipeline_runner.py — TelegramReporter._send_or_edit race condition
- src/scorm_agents/bot/handlers/conversation.py — LLM streaming (already uses edit_text, OK)
- tests/test_bot_handlers.py

## Tasks

<task type="auto">
  <name>Convert all callback handlers to edit-in-place pattern</name>
  <files>
    src/scorm_agents/bot/handlers/commands.py
    src/scorm_agents/bot/handlers/upload.py
  </files>
  <action>
    Change every callback handler that responds to inline button presses to EDIT
    the source message instead of sending a new one:

    ### commands.py

    1. **cb_my_courses** (line 63): Change `callback.message.answer(...)` calls to
       `callback.message.edit_text(...)`. There are 3 answer() calls in this handler:
       - "Сервис недоступен" (line 67) → edit_text
       - "Вы ещё не создавали курсов" (line 74) → edit_text with reply_markup
       - Course list (line 108) → edit_text with reply_markup
       NOTE: edit_text uses `reply_markup=` same as answer().

    2. **cb_back_menu** (line 158): Change `callback.message.answer(...)` to
       `callback.message.edit_text(...)`. This returns to main menu — must edit the
       current message, not spawn a new one.

    3. **cb_help** (line 168): Change `callback.message.answer(_HELP_TEXT)` to
       `callback.message.edit_text(_HELP_TEXT)`. Add reply_markup with a "◀️ Меню"
       back button so user can return to menu without a new message.

    4. **cb_download_course** (line 116): This one SHOULD remain as a new message
       (send_document), since we're sending a file. But the error messages within
       this handler should use edit_text.

    ### upload.py

    5. **cb_start_upload** (line 51): Change `callback.message.answer(...)` to
       `callback.message.edit_text(...)`. Both the free-tier limit message and the
       "Загрузите документы" message should edit in-place.

    6. **cb_upload_done** (line 152): Change `callback.message.answer(...)` calls to
       `callback.message.edit_text(...)`. The "no files" warning, error messages, and
       the "Задание создано" confirmation should all edit in-place.

    7. **cb_upload_more** (line 213): This one is fine — just uses callback.answer()
       toast, no message change needed.

    ### General pattern
    The edit_text signature is identical to answer for text+parse_mode+reply_markup.
    Wrap each edit_text in try/except to handle "message is not modified" errors gracefully.
    If the message can't be edited (e.g., it's too old or deleted), fall back to answer().
  </action>
  <verify>uv run pytest tests/test_bot_handlers.py -v</verify>
  <done>All callback handlers edit messages in-place; no new messages spawned on button clicks</done>
</task>

<task type="auto">
  <name>Fix TelegramReporter race condition and duplicate messages</name>
  <files>src/scorm_agents/bot/pipeline_runner.py</files>
  <action>
    The TelegramReporter has a race condition: multiple `asyncio.create_task(_send_or_edit)`
    calls fire before `_status_message_id` is set on the first message, causing duplicate
    messages in the chat (visible in the screenshot — 5 "Генерация курса" messages).

    Fix:
    1. Add an `asyncio.Lock` (`self._lock`) to `TelegramReporter.__init__`.
    2. In `_send_or_edit`, acquire the lock before checking/setting `_status_message_id`.
       This prevents the race where two tasks both see `_status_message_id is None` and
       both send new messages.
    3. Remove the separate "🚀 Генерация курса начата!" message from `run_pipeline_job`
       (line 220-224) — the TelegramReporter already shows the initial progress state
       with ⬜ stages, so this separate message is redundant and adds clutter.

    Also:
    4. In `run_pipeline_job`, after ZIP delivery, send "Курс успешно создан!" with
       main_menu_keyboard as a final EDIT of the progress message (not a new message).
       Use `reporter._send_or_edit(final_text, force=True)` or add a method
       `finalize(text, reply_markup)` that does one last edit with a keyboard.
       Actually — Telegram `edit_message_text` doesn't support reply_markup=InlineKeyboardMarkup
       with the same flexibility... CHECK: it DOES support `reply_markup` on edit_message_text.
       So: add a `finalize(text: str, reply_markup=None)` method to TelegramReporter that
       does a final edit with optional inline keyboard, replacing the progress state.
    5. Remove the follow-up "Курс успешно создан! Что дальше?" send_message (line 349-354),
       replace with `await reporter.finalize(...)`.
  </action>
  <verify>uv run pytest tests/ -v -k "progress or reporter"</verify>
  <done>TelegramReporter sends exactly ONE status message that it edits; no duplicate progress messages; pipeline completion edits final message with menu</done>
</task>

<task type="auto">
  <name>Handle Telegram file size limits and error boundaries</name>
  <files>
    src/scorm_agents/bot/pipeline_runner.py
    src/scorm_agents/bot/handlers/commands.py
    src/scorm_agents/bot/handlers/upload.py
  </files>
  <action>
    1. **pipeline_runner.py** — ZIP size check:
       - Before `send_document`, check `zip_path.stat().st_size > 50 * 1024 * 1024`
       - If too large: finalize reporter with "⚠️ Курс слишком большой для Telegram ({size} МБ).
         Свяжитесь с нами для получения файла." + main_menu keyboard
       - Still mark job completed, create course record
       - Wrap `send_document` in try/except TelegramBadRequest — if delivery fails,
         finalize with "Курс готов, но не удалось отправить. Скачайте через «Мои курсы»."

    2. **pipeline_runner.py** — Error message:
       - Add `reply_markup=main_menu_keyboard()` to the error message (line 367-371)
         so users aren't stuck after a failure

    3. **upload.py** — Upload file limit:
       - In `on_document`, check `len(uploaded) >= 10` before accepting
       - If limit reached: "⚠️ Максимум 10 файлов. Нажмите «Готово»."

    4. **upload.py** — Download error:
       - Wrap `bot.download()` in try/except; on failure, reply with
         "⚠️ Не удалось загрузить файл. Попробуйте ещё раз."

    5. **commands.py** — cb_my_courses error boundary:
       - Wrap handler body in try/except; on error, edit message with
         "❌ Ошибка загрузки курсов." + main_menu keyboard

    6. **commands.py** — cb_download_course:
       - Wrap send_document in try/except TelegramBadRequest for re-downloads too
  </action>
  <verify>uv run pytest tests/ -v</verify>
  <done>ZIP size check exists; all error states provide navigation; upload limits enforced</done>
</task>

## Success Criteria
- [ ] Button presses EDIT the current message — no new messages spawned (like BotFather)
- [ ] Pipeline progress shows exactly ONE message that updates in-place
- [ ] No duplicate "Генерация курса" messages
- [ ] Pipeline completion edits the progress message with final status + menu
- [ ] ZIP files > 50 MB are detected and user is informed
- [ ] Upload limited to 10 files per course
- [ ] All error states show navigation keyboard
- [ ] All existing tests pass
