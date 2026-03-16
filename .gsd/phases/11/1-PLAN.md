---
phase: 11
plan: 1
wave: 1
---

# Plan 11.1: Syllabus Config FSM + DB + Upload Flow Integration

## Objective
Add a 2-question syllabus configuration step between the upload "Готово" button and job creation. The user sets course duration (hours) and section count, which are persisted in the database and passed forward to the pipeline. This plan handles the FSM states, database schema, and upload handler rewiring — NOT the architect agent changes or syllabus display.

## Context
- .gsd/SPEC.md
- .gsd/DECISIONS.md (ADR-021 through ADR-024)
- src/scorm_agents/bot/handlers/upload.py
- src/scorm_agents/bot/states.py
- src/scorm_agents/bot/db.py
- src/scorm_agents/bot/models.py
- src/scorm_agents/bot/pipeline_runner.py

## Tasks

<task type="auto">
  <name>Add syllabus_config DB table + Pydantic model + DB functions</name>
  <files>
    src/scorm_agents/bot/db.py
    src/scorm_agents/bot/models.py
  </files>
  <action>
    1. Add new table `syllabus_config` to `_SCHEMA` in db.py:
       ```sql
       CREATE TABLE IF NOT EXISTS syllabus_config (
           id          INTEGER PRIMARY KEY AUTOINCREMENT,
           user_id     INTEGER NOT NULL REFERENCES users(id),
           course_hours REAL NOT NULL DEFAULT 2.0,
           num_sections INTEGER NOT NULL DEFAULT 3,
           created_at  TEXT NOT NULL,
           UNIQUE(user_id)
       );
       ```
       Use UNIQUE(user_id) — only one pending config per user at a time (upsert pattern).
    
    2. Add `SyllabusConfig` model to models.py:
       ```python
       class SyllabusConfig(BaseModel):
           id: int
           user_id: int
           course_hours: float = 2.0
           num_sections: int = 3
           created_at: datetime
       ```
    
    3. Add DB functions to db.py:
       - `upsert_syllabus_config(db, user_id, course_hours, num_sections) -> SyllabusConfig`
         INSERT OR REPLACE with current timestamp
       - `get_syllabus_config(db, user_id) -> SyllabusConfig | None`
         SELECT by user_id
       - `delete_syllabus_config(db, user_id) -> None`
         DELETE by user_id (cleanup after job creation)
    
    4. Add `_row_to_syllabus_config()` helper
    
    - Import `SyllabusConfig` in db.py's model imports
    - Do NOT add any migration logic — the table is created via `CREATE TABLE IF NOT EXISTS`
  </action>
  <verify>uv run python -c "from scorm_agents.bot.db import upsert_syllabus_config, get_syllabus_config, delete_syllabus_config; print('OK')"</verify>
  <done>All three DB functions importable. SyllabusConfig model in models.py. Table schema in _SCHEMA.</done>
</task>

<task type="auto">
  <name>Add SyllabusConfigStates FSM + rewire upload flow</name>
  <files>
    src/scorm_agents/bot/states.py
    src/scorm_agents/bot/handlers/upload.py
  </files>
  <action>
    1. Add new FSM state group to states.py:
       ```python
       class SyllabusConfigStates(StatesGroup):
           """Syllabus configuration flow states."""
           asking_hours = State()     # waiting for course duration
           asking_sections = State()  # waiting for section count
       ```
    
    2. Rewire `cb_upload_done` in upload.py:
       - After validating uploads exist and user is registered, instead of creating a job immediately:
       - Save default syllabus config: `await upsert_syllabus_config(db, user.id, 2.0, 3)`
       - Set FSM state to `SyllabusConfigStates.asking_hours`
       - Display message:
         ```
         ⚙️ <b>Настройка курса</b>

         Сколько часов должен длиться курс?

         Отправьте число (например: 2, 4, 8) или нажмите кнопку:
         ```
       - Show inline keyboard with quick-pick buttons:
         `1 час` | `2 часа` | `4 часа` | `8 часов` + `🏠 Меню` button
       - Move the existing job-creation logic from `cb_upload_done` into a NEW internal function `_create_and_enqueue_job(callback_or_message, user, db, queue)` so Plan 11.2 can call it after syllabus display
    
    3. Add handler for hours response (both button callback and text message):
       - `cb_config_hours(callback, state)` for inline buttons (`config_hours_1`, `config_hours_2`, etc.)
       - `on_config_hours_text(message, state)` for free-text number input during `asking_hours`
       - Both: validate number > 0, update syllabus_config with hours, transition to `asking_sections`
       - Display:
         ```
         ✅ Длительность: {hours} ч.

         Сколько разделов (модулей) в курсе?

         Отправьте число или нажмите кнопку:
         ```
       - Inline keyboard: `2` | `3` | `5` | `7` + `🏠 Меню`
    
    4. Add handler for sections response:
       - `cb_config_sections(callback, state)` for inline buttons
       - `on_config_sections_text(message, state)` for free-text
       - Both: validate number >= 1, update syllabus_config, then call `_create_and_enqueue_job()`
       - `_create_and_enqueue_job` does the same thing current `cb_upload_done` does after the upload validation:
         clean stale files, create job, clear pending uploads, enqueue, show position message, clear FSM state
    
    5. Add `🏠 Меню` handler for both config states that returns to main menu (preserve syllabus config in DB per ADR-023)
    
    - Do NOT pass constraints to architect yet — that's Plan 11.2
    - The menu-back handler should save current partial config state in DB before clearing FSM (so user can return and complete later)
  </action>
  <verify>uv run python -c "from scorm_agents.bot.states import SyllabusConfigStates; print('States OK')"</verify>
  <done>Upload flow redirects to 2-question config before job creation. Hours and sections saved to DB. FSM states work. Job queueing moved to shared function.</done>
</task>

<task type="auto">
  <name>Pass syllabus config to pipeline_runner → architect</name>
  <files>
    src/scorm_agents/bot/pipeline_runner.py
    src/scorm_agents/bot/db.py
  </files>
  <action>
    1. In `run_pipeline_job()`, AFTER loading the job from DB (line ~244), load the syllabus config:
       ```python
       from scorm_agents.bot.db import get_syllabus_config, delete_syllabus_config
       syllabus_config = await get_syllabus_config(db, job.user_id)
       ```
    
    2. Pass config to `run_architect()` as new kwargs `course_hours` and `num_sections`:
       ```python
       structure = await run_architect(
           settings,
           on_message=_architect_msg_adapter,
           doc_ids=doc_ids,
           callbacks=callbacks,
           course_hours=syllabus_config.course_hours if syllabus_config else None,
           num_sections=syllabus_config.num_sections if syllabus_config else None,
       )
       ```
    
    3. Clean up syllabus config after successful architect run:
       ```python
       if syllabus_config:
           await delete_syllabus_config(db, job.user_id)
       ```
    
    - The actual architect prompt changes happen in Plan 11.2
    - For now, `run_architect()` just ignores the new kwargs until Plan 11.2 adds them
  </action>
  <verify>uv run python -c "from scorm_agents.bot.pipeline_runner import run_pipeline_job; print('OK')"</verify>
  <done>Pipeline runner reads syllabus_config from DB and passes to architect. Config cleaned up after architect run.</done>
</task>

## Success Criteria
- [ ] `syllabus_config` table exists in schema, with upsert/get/delete functions
- [ ] Upload "Готово" → asks hours → asks sections → creates job
- [ ] Quick-pick buttons work for both questions
- [ ] Free-text numeric input accepted for both questions
- [ ] Menu button during config returns to main menu, preserving config in DB
- [ ] Pipeline runner reads config and passes to architect (kwargs ignored for now)
