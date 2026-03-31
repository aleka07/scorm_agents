---
phase: quick
plan: 260331-gdc
type: execute
wave: 1
depends_on: []
files_modified: [
  src/scorm_agents/bot/db.py,
  src/scorm_agents/bot/migrations.py
]
autonomous: true
requirements: [DB-MIGRATE-01, DB-MIGRATE-02, DB-MIGRATE-03]

must_haves:
  truths:
    - "Existing databases automatically get the language column added on startup"
    - "Migration system tracks schema version to prevent duplicate migrations"
    - "New databases are created with the full schema including language column"
    - "Migration failures are logged but don't crash the bot"
  artifacts:
    - path: "src/scorm_agents/bot/migrations.py"
      provides: "Migration system with version tracking and runner"
      min_lines: 80
      exports: ["run_migrations", "MIGRATIONS"]
    - path: "src/scorm_agents/bot/db.py"
      provides: "Updated init_db with automatic migration on startup"
      contains: ["await run_migrations", "pragma_table_info check"]
  key_links:
    - from: "init_db()"
      to: "run_migrations()"
      via: "await run_migrations(db) after schema creation"
      pattern: "run_migrations.*db"
    - from: "migrations.py"
      to: "syllabus_config table"
      via: "ALTER TABLE ADD COLUMN"
      pattern: "ADD COLUMN language"
---

<objective>
Create a lightweight SQLite migration system to handle the missing "language" column in existing bot databases. The system tracks schema version and applies migrations automatically on startup.

Purpose: Fix the OperationalError when existing databases try to save language selection, ensuring backward compatibility with old data/bot.db files.
Output: Migration module and updated db.py with auto-migration on init.
</objective>

<execution_context>
@$HOME/.config/opencode/get-shit-done/workflows/execute-plan.md
@$HOME/.config/opencode/get-shit-done/templates/summary.md
</execution_context>

<context>
@src/scorm_agents/bot/db.py
@src/scorm_agents/bot/models.py

## Current State

The `db.py` file has:
1. `_SCHEMA` string (lines 19-83) defining all tables including `language` column in `syllabus_config`
2. `_migrate_add_language_column()` helper (lines 576-585) that adds the column if missing
3. `init_db()` function (lines 90-101) that creates tables but NEVER calls the migration

## Problem

When users have an existing `data/bot.db` created before the language feature:
- The `syllabus_config` table exists WITHOUT the `language` column
- `upsert_language_config()` tries to INSERT with `language` column → OperationalError
- No migration is run to add the column

## Solution Approach

Create `migrations.py` module with:
1. `schema_version` table to track migration state
2. Migration registry (list of async functions with version numbers)
3. `run_migrations(db)` that applies pending migrations in order
4. Call `run_migrations()` in `init_db()` after schema setup

Migration #1 will use the existing `_migrate_add_language_column` logic.
</context>

<tasks>

<task type="auto">
  <name>Task 1: Create migrations.py module with version tracking</name>
  <files>src/scorm_agents/bot/migrations.py</files>
  <action>
Create `src/scorm_agents/bot/migrations.py` with:
1. Module docstring explaining migration system
2. `_ensure_schema_version_table(db)` - creates tracking table if not exists
3. `_get_current_version(db)` - returns current schema version (0 if new)
4. `_set_version(db, version)` - updates schema version after migration
5. `MIGRATIONS` list - ordered list of (version, name, async_function) tuples
6. `run_migrations(db)` - main entry point that:
   - Creates schema_version table if missing
   - Gets current version
   - Runs all migrations with version > current_version
   - Updates version after each successful migration
   - Logs each migration applied
   - Handles errors gracefully (log but don't raise)

Migration #1 (version 1): Add language column to syllabus_config
- Check if column exists using `pragma_table_info('syllabus_config')`
- If missing: `ALTER TABLE syllabus_config ADD COLUMN language TEXT NOT NULL DEFAULT 'ru'`
- Update version to 1

Use existing patterns from db.py (async/await, aiosqlite, logging).
Add type hints and docstrings following project conventions.
  </action>
  <verify>
    <automated>
python -c "
import asyncio
import sys
sys.path.insert(0, 'src')
from scorm_agents.bot.migrations import MIGRATIONS, run_migrations
assert len(MIGRATIONS) >= 1, 'Expected at least 1 migration'
assert MIGRATIONS[0][0] == 1, 'First migration should be version 1'
assert 'language' in MIGRATIONS[0][1], 'Migration should mention language'
print('migrations.py: OK')
"
    </automated>
  </verify>
  <done>
    - migrations.py exists with version tracking infrastructure
    - MIGRATIONS list contains at least migration #1 for language column
    - run_migrations() function exported and ready to use
  </done>
</task>

<task type="auto">
  <name>Task 2: Integrate migrations into init_db() and export</name>
  <files>src/scorm_agents/bot/db.py</files>
  <action>
Modify `src/scorm_agents/bot/db.py`:

1. Add import at top:
   ```python
   from scorm_agents.bot.migrations import run_migrations
   ```

2. Modify `init_db()` function (around line 90-101):
   - After `await db.executescript(_SCHEMA)` and `await db.commit()`
   - Add: `await run_migrations(db)`
   - This ensures migrations run after schema creation for both:
     - New databases (will have version table + run migrations against fresh schema)
     - Existing databases (will add version table + run pending migrations)

3. Remove or deprecate the standalone `_migrate_add_language_column()` function (lines 576-585):
   - Either delete it (since it's now in migrations.py)
   - Or keep as a comment noting it's superseded by migration #1
   - If keeping, add deprecation comment: `# DEPRECATED: Use migration #1 in migrations.py`

4. Update `__all__` export list at bottom of file (if exists) to not export the deprecated helper.

The flow should be:
1. Create/connect to database
2. Execute base schema (creates all tables as defined in _SCHEMA)
3. Run migrations (adds version tracking, applies any pending schema changes)
4. Return connection ready for use
  </action>
  <verify>
    <automated>
python -c "
import sys
sys.path.insert(0, 'src')

# Check that run_migrations is imported and would be called
import inspect
from scorm_agents.bot import db

source = inspect.getsource(db.init_db)
assert 'run_migrations' in source, 'init_db should call run_migrations'
print('db.py integration: OK - run_migrations call found in init_db')
"
    </automated>
  </verify>
  <done>
    - init_db() calls run_migrations(db) after schema creation
    - Import statement added at top of db.py
    - Deprecated _migrate_add_language_column marked or removed
  </done>
</task>

<task type="auto">
  <name>Task 3: Test migration with real database scenarios</name>
  <files>tests/test_migrations.py</files>
  <action>
Create test file `tests/test_migrations.py` to verify the migration system works:

1. Test migration on fresh database:
   - Create temp database with init_db()
   - Verify schema_version table exists
   - Verify version is set to 1 (or highest migration)
   - Verify syllabus_config has language column

2. Test migration on simulated "old" database (no language column):
   - Create a temp database manually with CREATE TABLE syllabus_config (without language)
   - Call run_migrations()
   - Verify language column now exists
   - Verify version updated to 1

3. Test idempotency:
   - Run migrations twice
   - Should not error, should detect already at target version

4. Test default values:
   - After migration, insert a row without specifying language
   - Verify it defaults to 'ru'

Use aiosqlite for async database operations in tests.
Use pytest-asyncio marker.
Use tempfile for test databases.

Reference existing test patterns from test_bot_db.py and test_language_selection.py.
  </action>
  <verify>
    <automated>pytest tests/test_migrations.py -v</automated>
  </verify>
  <done>
    - tests/test_migrations.py exists with 3+ test cases
    - Tests pass showing migration works on fresh and old databases
    - Tests verify idempotency (running twice is safe)
  </done>
</task>

</tasks>

<verification>
Overall verification checks:

1. Migration system can be imported: `from scorm_agents.bot.migrations import run_migrations`
2. New databases get full schema with language column via normal init_db() flow
3. Simulated "old" database (syllabus_config without language) gets column added by migrations
4. Running migrations twice is idempotent (no errors)
5. All existing tests still pass (backward compatibility): `pytest tests/test_bot_db.py -v`
</verification>

<success_criteria>
- [ ] migrations.py module exists with version tracking and runner
- [ ] Migration #1 adds language column to syllabus_config
- [ ] init_db() calls run_migrations() automatically
- [ ] Old databases (without language column) get upgraded automatically
- [ ] New databases work correctly with full schema
- [ ] tests/test_migrations.py validates the migration system
- [ ] All existing bot tests still pass
</success_criteria>

<output>
After completion, create `.planning/quick/260331-gdc-create-db-migrations/260331-gdc-SUMMARY.md`
</output>
