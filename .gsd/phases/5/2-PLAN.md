---
phase: 5
plan: 2
wave: 2
---

# Plan 5.2: UX Polish & Edge Case Handling

## Objective
Harden the bot against edge cases, improve error UX, and handle Telegram
platform limits gracefully. This plan addresses the ROADMAP requirement:
"Polish inline keyboards, error handling, edge cases, and UX. Ensure graceful
handling of Telegram file size limits, failed pipelines, and concurrent users."

## Context
- .gsd/SPEC.md
- src/scorm_agents/bot/pipeline_runner.py — TelegramReporter + run_pipeline_job
- src/scorm_agents/bot/handlers/upload.py — upload flow
- src/scorm_agents/bot/handlers/commands.py — menu/help/courses
- src/scorm_agents/bot/handlers/conversation.py — LLM chat
- src/scorm_agents/bot/queue.py — JobQueue
- src/scorm_agents/bot/keyboards.py — keyboard definitions
- tests/test_bot_handlers.py

## Tasks

<task type="auto">
  <name>Handle Telegram file size limits for ZIP delivery</name>
  <files>src/scorm_agents/bot/pipeline_runner.py</files>
  <action>
    Telegram Bot API limits file uploads to 50 MB. Add a check in `run_pipeline_job`
    BEFORE sending the ZIP:
    
    1. After packaging completes, check `zip_path.stat().st_size`
    2. If > 50 MB (50 * 1024 * 1024):
       - Send a message: "⚠️ Курс слишком большой для отправки в Telegram ({size} МБ).
         Свяжитесь с нами для получения файла."
       - Still mark job as completed and create course record
       - Log a warning
    3. If <= 50 MB: send normally (existing behavior)

    Also improve the error message in the except block — add a main_menu_keyboard()
    reply_markup to the error message so users aren't stuck.

    Also add a `try/except` around the ZIP delivery `send_document` call specifically,
    catching `aiogram.exceptions.TelegramBadRequest` for cases like network errors
    during upload. If send fails, still mark job completed but message user that
    delivery failed and they can re-download from "My Courses".
  </action>
  <verify>uv run pytest tests/ -v -k "pipeline or progress"</verify>
  <done>ZIP size check exists; error messages include menu keyboard; delivery failure handled gracefully</done>
</task>

<task type="auto">
  <name>Polish error handling and edge cases across handlers</name>
  <files>
    src/scorm_agents/bot/handlers/commands.py
    src/scorm_agents/bot/handlers/upload.py
    src/scorm_agents/bot/handlers/conversation.py
  </files>
  <action>
    1. **commands.py** — `cb_my_courses`:
       - Add try/except around the entire handler body; on error, send
         "❌ Ошибка загрузки курсов. Попробуйте позже." with main_menu_keyboard()
       - Truncate long course titles in download buttons (already at 30, OK)

    2. **upload.py** — `on_document`:
       - Add a files-per-upload limit (max 10 files). If user sends >10, message:
         "⚠️ Максимум 10 файлов за раз. Нажмите «Готово» для создания курса."
       - Add try/except around `bot.download()` — if download fails, message user
         and don't add to uploaded list

    3. **conversation.py** — `on_text_message`:
       - Ensure the LLM streaming has a top-level try/except that sends a friendly
         error message instead of silently failing
       - Add timeout handling: if stream_response takes too long (>120s),
         send "⚠️ Время ожидания ответа истекло. Попробуйте ещё раз."

    4. **commands.py** — `cb_download_course`:
       - Add `try/except TelegramBadRequest` around `send_document` for re-downloads
         too, with a helpful message if the file is too large or corrupted

    All error messages should include `reply_markup=main_menu_keyboard()` where
    appropriate so users are never left without navigation.
  </action>
  <verify>uv run pytest tests/test_bot_handlers.py -v</verify>
  <done>All handlers have proper error boundaries; users always have navigation options</done>
</task>

## Success Criteria
- [ ] ZIP files > 50 MB are detected and user is informed (not a crash)
- [ ] Failed ZIP delivery doesn't lose the course (re-download via My Courses)
- [ ] Upload handler enforces 10-file limit
- [ ] Download errors are caught gracefully
- [ ] All error states show main menu keyboard for navigation
- [ ] LLM conversation has timeout + error handling
- [ ] All existing tests pass
