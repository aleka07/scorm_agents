---
phase: 5
plan: 1
wave: 1
---

# Plan 5.1: Admin Commands & Statistics

## Objective
Implement admin-only Telegram commands for user management and usage monitoring.
The `admin_ids` config field already exists in `BotSettings` — this plan wires up
the actual admin handler with `/admin`, `/users`, `/stats`, and `/logs` commands,
all gated by the admin ID list.

## Context
- .gsd/SPEC.md
- src/scorm_agents/bot/config.py — `BotSettings.admin_ids` (already exists)
- src/scorm_agents/bot/db.py — existing query functions
- src/scorm_agents/bot/models.py — User, Job, Course models
- src/scorm_agents/bot/handlers/commands.py — existing command router pattern
- src/scorm_agents/bot/main.py — router registration
- tests/test_bot_db.py — existing DB test pattern
- tests/test_bot_handlers.py — existing handler test pattern

## Tasks

<task type="auto">
  <name>Add admin DB query functions</name>
  <files>src/scorm_agents/bot/db.py</files>
  <action>
    Add these async functions to db.py:
    
    1. `list_all_users(db) -> list[User]` — return all users ordered by registered_at desc
    2. `get_usage_stats(db) -> dict` — returns aggregate stats:
       - total_users (count of users)
       - total_courses (count of courses)
       - total_jobs (count of jobs) 
       - completed_jobs (count where status='completed')
       - failed_jobs (count where status='failed')
       - avg_completion_time_seconds (average of completed_at - started_at for completed jobs)
    3. `get_recent_jobs(db, limit=20) -> list[Job]` — return recent jobs across all users with user info, newest first

    Follow existing patterns (aiosqlite, row_to_* converters, type annotations).
  </action>
  <verify>uv run pytest tests/test_bot_db.py -v</verify>
  <done>All 3 functions return correct data; existing DB tests still pass</done>
</task>

<task type="auto">
  <name>Create admin handler with command routing</name>
  <files>
    src/scorm_agents/bot/handlers/admin.py (NEW)
    src/scorm_agents/bot/handlers/__init__.py
    src/scorm_agents/bot/main.py
  </files>
  <action>
    Create `handlers/admin.py` with an `admin_router` Router:

    1. **Admin guard filter**: Create an `AdminFilter` (aiogram filter) that checks
       `message.from_user.id in settings.admin_ids`. If admin_ids is empty, deny all.
       Load settings via `get_bot_settings()`.

    2. **`/admin` command**: Shows admin panel with inline buttons:
       - 👥 Пользователи (callback: `admin_users`)
       - 📈 Статистика (callback: `admin_stats`)
       - 📋 Логи генераций (callback: `admin_logs`)

    3. **`admin_users` callback**: Calls `list_all_users()`, shows a formatted list:
       - Each user: name, phone (or "нет"), registered date, free_runs_used
       - Max 20 users per page

    4. **`admin_stats` callback**: Calls `get_usage_stats()`, shows:
       - Total users, total courses, completed/failed jobs
       - Average completion time

    5. **`admin_logs` callback**: Calls `get_recent_jobs()`, shows:
       - Each job: ID, user name (id), status, title, created_at, elapsed time
       - Max 20 recent jobs

    6. Register `admin_router` in `main.py` BEFORE `commands_router`.
       Add `/admin` to `_BOT_COMMANDS` list.

    All messages are in Russian, formatted with HTML tags for Telegram.
    Use the `_dp_db` pattern from existing handlers to access DB.
    Avoid creating the settings object inside the filter on every call — cache or
    use module-level access as in upload.py.
  </action>
  <verify>uv run pytest tests/test_bot_handlers.py tests/test_bot_db.py -v</verify>
  <done>Admin router exists, is registered in main.py, all commands work for admin IDs only</done>
</task>

<task type="auto">
  <name>Add admin tests</name>
  <files>
    tests/test_bot_handlers.py
    tests/test_bot_db.py
  </files>
  <action>
    1. In `test_bot_db.py`, add tests:
       - `test_list_all_users` — creates 3 users, asserts all returned
       - `test_get_usage_stats` — creates users+jobs+courses, asserts stat counts
       - `test_get_recent_jobs` — creates jobs, asserts ordering and limit

    2. In `test_bot_handlers.py`, add tests:
       - `test_admin_router_exists` — asserts admin_router.name == "admin"
       - `test_admin_filter_rejects_non_admin` — unit test AdminFilter with non-admin ID

    Follow existing test patterns (pytest-asyncio fixtures, temp DB).
  </action>
  <verify>uv run pytest tests/test_bot_db.py tests/test_bot_handlers.py -v</verify>
  <done>All new tests pass; all existing tests still pass</done>
</task>

## Success Criteria
- [ ] `/admin` command returns admin panel (only for configured admin IDs)
- [ ] `admin_users` shows user list with registration info
- [ ] `admin_stats` shows aggregate usage statistics
- [ ] `admin_logs` shows recent job generation logs
- [ ] Non-admin users see no response to /admin
- [ ] All new and existing tests pass
