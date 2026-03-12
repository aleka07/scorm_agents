---
phase: 4
plan: 2
wave: 1
---

# Plan 4.2: My Courses View & Re-Download

## Objective
Implement the "📊 Мои курсы" callback to display the user's course history with status, creation date, and a re-download button for completed courses. Move the handler from the placeholder in `commands.py` into its own module for clarity. Add a completion notification with main menu keyboard after pipeline delivery.

## Context
- .gsd/SPEC.md
- src/scorm_agents/bot/handlers/commands.py (existing placeholder)
- src/scorm_agents/bot/db.py (get_user_courses, get_user_jobs)
- src/scorm_agents/bot/pipeline_runner.py (completion message)
- src/scorm_agents/bot/keyboards.py
- src/scorm_agents/bot/main.py

## Tasks

<task type="auto">
  <name>Implement my_courses handler with course list and re-download</name>
  <files>src/scorm_agents/bot/handlers/commands.py, src/scorm_agents/bot/db.py</files>
  <action>
    Replace the placeholder `cb_my_courses` in commands.py with a full implementation:
    
    1. Load DB from `callback.bot.__dict__["_dp_db"]`
    2. Call `get_user_jobs(db, callback.from_user.id)` to get all jobs
    3. Build an HTML-formatted message listing courses:
       - For each job: title (or "Без названия"), status emoji (✅/⏳/❌), date
       - Max 10 most recent
       - If no courses: show "Вы ещё не создавали курсов"
    4. For completed jobs with zip_path, add inline keyboard buttons:
       - `InlineKeyboardButton(text="📥 Скачать", callback_data=f"download_{job.id}")`
    5. Add a new callback handler `cb_download_course` matching `F.data.startswith("download_")`:
       - Parse job_id from callback_data
       - Load job from DB
       - Verify job belongs to requesting user
       - Send the ZIP file via `bot.send_document(FSInputFile(job.zip_path))`
       - Handle missing file (cleaned up) gracefully with error message
    
    Why: Users need to see their course history and re-download completed courses.
    Why not separate module: Keep it simple — the handler is small enough for commands.py.
  </action>
  <verify>uv run pytest tests/test_bot_handlers.py tests/test_bot_db.py -v</verify>
  <done>my_courses callback shows formatted course list; completed courses have download buttons; download callback sends ZIP file</done>
</task>

<task type="auto">
  <name>Add main menu keyboard to completion notification</name>
  <files>src/scorm_agents/bot/pipeline_runner.py</files>
  <action>
    In `run_pipeline_job()`, after the ZIP delivery `send_document()`:
    1. Send a follow-up message with main menu keyboard:
       ```
       "🎉 Курс успешно создан!\n\nЧто дальше?"
       ```
       with `reply_markup=main_menu_keyboard()`
    
    This replaces the bare "course ready" caption and gives the user clear next actions.
    
    Import: `from scorm_agents.bot.keyboards import main_menu_keyboard`
    
    Why: After receiving the ZIP, users need guidance on what to do next (create another course, view history, etc.).
  </action>
  <verify>uv run python -c "from scorm_agents.bot.keyboards import main_menu_keyboard; print(main_menu_keyboard())"</verify>
  <done>Pipeline completion sends a follow-up message with main menu keyboard after ZIP delivery</done>
</task>

## Success Criteria
- [ ] "📊 Мои курсы" button shows a formatted list of user's courses with status
- [ ] Completed courses have a "📥 Скачать" download button
- [ ] Download button sends the ZIP file to the user
- [ ] Missing ZIP files are handled gracefully
- [ ] Pipeline completion includes main menu keyboard for next actions
