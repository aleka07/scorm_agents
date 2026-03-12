---
phase: 1
plan: 1
wave: 1
---

# Plan 1.1: Project Structure, Docker & Database Schema

## Objective
Set up the Telegram bot project structure inside the existing repo, create the Dockerfile + docker-compose.yml, and define the SQLite database schema with `aiosqlite`. This is the foundation everything else builds on.

## Context
- .gsd/SPEC.md
- .gsd/ROADMAP.md (Phase 1 description)
- src/scorm_agents/config.py (existing pydantic-settings pattern)
- pyproject.toml (existing dependencies)
- .env (existing env vars — new SCORM_TELEGRAM_* vars needed)

## Tasks

<task type="auto">
  <name>Create bot package structure + config</name>
  <files>
    src/scorm_agents/bot/__init__.py [NEW]
    src/scorm_agents/bot/config.py [NEW]
    src/scorm_agents/bot/main.py [NEW]
  </files>
  <action>
    1. Create `src/scorm_agents/bot/` package with `__init__.py`
    2. Create `bot/config.py` — extend the existing pydantic-settings `Settings` class with Telegram-specific settings:
       - `telegram_bot_token: str` (env: SCORM_TELEGRAM_BOT_TOKEN)
       - `telegram_admin_ids: list[int]` (env: SCORM_TELEGRAM_ADMIN_IDS, comma-separated)
       - `telegram_db_path: str = "./data/bot.db"` (env: SCORM_TELEGRAM_DB_PATH)
       - `telegram_max_free_runs: int = 1` (env: SCORM_TELEGRAM_MAX_FREE_RUNS)
       - Use existing `config.py` pattern (inherit from Settings or create a `BotSettings` subclass)
    3. Create `bot/main.py` — the entry point:
       - Initializes `Bot` and `Dispatcher` from aiogram
       - Includes all routers (from future plans)
       - Starts polling
       - Accepts `--token` CLI option or reads from env
    4. Add `aiogram>=3.14` and `aiosqlite>=0.20` to `pyproject.toml` dependencies
    5. Add `SCORM_TELEGRAM_BOT_TOKEN`, `SCORM_TELEGRAM_ADMIN_IDS`, `SCORM_TELEGRAM_DB_PATH` to `.env.example`
  </action>
  <verify>
    uv run python -c "from scorm_agents.bot.config import BotSettings; print(BotSettings.__fields__.keys())"
  </verify>
  <done>
    - `src/scorm_agents/bot/` package exists with `__init__.py`, `config.py`, `main.py`
    - `BotSettings` loads telegram-related env vars
    - `aiogram` and `aiosqlite` are in pyproject.toml
  </done>
</task>

<task type="auto">
  <name>SQLite database schema + repository layer</name>
  <files>
    src/scorm_agents/bot/db.py [NEW]
    src/scorm_agents/bot/models.py [NEW]
  </files>
  <action>
    1. Create `bot/models.py` — Pydantic models for database entities:
       - `User`: id (Telegram user_id), phone, full_name, language_code, registered_at, free_runs_used
       - `Course`: id, user_id, title, status (pending/generating/completed/failed), created_at, completed_at, zip_path
       - `Conversation`: id, user_id, role, content, created_at (for LLM memory)
    2. Create `bot/db.py` — async database layer using `aiosqlite`:
       - `async def init_db(db_path: str)` — creates tables if not exist, returns connection
       - `async def get_or_create_user(db, telegram_id, full_name, phone=None) -> User`
       - `async def update_user_phone(db, telegram_id, phone)`
       - `async def get_user(db, telegram_id) -> User | None`
       - `async def create_course(db, user_id, title) -> Course`
       - `async def update_course_status(db, course_id, status, zip_path=None)`
       - `async def get_user_courses(db, user_id) -> list[Course]`
       - `async def get_free_runs_used(db, user_id) -> int`
       - `async def save_message(db, user_id, role, content)`
       - `async def get_conversation(db, user_id, limit=50) -> list[Conversation]`
       - Use parameterized queries (no f-strings for SQL)
       - WAL mode for concurrent reads
  </action>
  <verify>
    uv run python -c "
import asyncio, tempfile, os
from scorm_agents.bot.db import init_db, get_or_create_user, get_user
async def test():
    with tempfile.TemporaryDirectory() as d:
        db = await init_db(os.path.join(d, 'test.db'))
        user = await get_or_create_user(db, 12345, 'Test User')
        assert user.full_name == 'Test User'
        fetched = await get_user(db, 12345)
        assert fetched is not None
        await db.close()
        print('DB OK')
asyncio.run(test())
"
  </verify>
  <done>
    - `bot/db.py` creates SQLite tables (users, courses, conversations) with WAL mode
    - CRUD ops for users, courses, conversations work end-to-end
    - All queries use parameterized SQL
  </done>
</task>

<task type="auto">
  <name>Dockerfile + docker-compose.yml</name>
  <files>
    Dockerfile [NEW]
    docker-compose.yml [NEW]
  </files>
  <action>
    1. Create `Dockerfile` at project root:
       - Base: `python:3.12-slim`
       - Install `uv` via pip
       - Copy pyproject.toml + uv.lock first (cache layer)
       - `uv sync --frozen --no-dev` to install deps
       - Copy src/ and required files
       - ENTRYPOINT: `uv run python -m scorm_agents.bot.main`
       - Non-root user for security
    2. Create `docker-compose.yml`:
       - Service `bot`:
         - Build from Dockerfile
         - `network_mode: host` (to access vLLM at 192.168.8.7:8000, ChromaDB, Langfuse)
         - Volume mount for data persistence: `./data:/app/data`
         - env_file: `.env`
         - restart: unless-stopped
       - NOTE: Do NOT include vLLM/ChromaDB/Langfuse services — they're already running on host
    3. Add `.dockerignore` to exclude `.venv`, `.git`, `__pycache__`, `output/`, `data/chroma/`
  </action>
  <verify>
    docker compose config
  </verify>
  <done>
    - `Dockerfile` builds successfully
    - `docker-compose.yml` validates with `docker compose config`
    - `.dockerignore` excludes build artifacts
    - Bot container can reach host network services
  </done>
</task>

## Success Criteria
- [ ] `src/scorm_agents/bot/` package exists with config, db, models modules
- [ ] SQLite schema creates users/courses/conversations tables
- [ ] DB CRUD operations work in isolation test
- [ ] `Dockerfile` and `docker-compose.yml` are valid
- [ ] New dependencies (`aiogram`, `aiosqlite`) are in `pyproject.toml`
