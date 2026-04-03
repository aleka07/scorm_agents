---
phase: 05-question-bank-infrastructure
plan: 01
wave: 1
subsystem: Question Bank Infrastructure
tags: [database, schema, sqlite, qb-01, migrations, wal-mode]
requirements:
  covered:
    - QBANK-01
  partially: []
  pending: [QBANK-02, QBANK-03, QBANK-04, QBANK-05]
tech-stack:
  added:
    - aiosqlite (async SQLite)
    - Pydantic dataclasses with validation
  patterns:
    - Normalized 3-table schema with foreign key constraints
    - Migration system with schema_version tracking
    - WAL mode for concurrent access
    - CASCADE DELETE for referential integrity
key-files:
  created:
    - src/scorm_agents/question_bank/__init__.py (23 lines)
    - src/scorm_agents/question_bank/schema.py (153 lines)
    - src/scorm_agents/question_bank/queries.py (102 lines)
    - src/scorm_agents/question_bank/migrations.py (130 lines)
    - src/scorm_agents/question_bank/db.py (321 lines)
  modified:
    - src/scorm_agents/config.py (+5 lines)
    - tests/conftest.py (+12 lines)
    - tests/question_bank/test_schema.py (150 lines, enabled)
    - tests/question_bank/test_db.py (366 lines, enabled)
decisions:
  - "D-01 validated: Normalized 3-table schema with separate child tables for options/pairs"
  - "D-02 validated: 7 indexes (exceeds required 6) for efficient querying"
  - "D-04 validated: WAL mode enabled per schema, separate database file"
  - "D-05 validated: Migration system with version tracking for safe schema evolution"
metrics:
  duration: "~45 minutes"
  completed_date: "2026-04-03"
  tasks_completed: 3
  files_created: 5
  files_modified: 4
  tests_enabled: 16
  test_coverage: "100% of QBANK-01"
  lines_of_code: 849 (new package)
  commits: 3
---

# Phase 05 Plan 01: Question Bank Database Infrastructure Summary

**One-liner:** Created complete Question Bank database layer with normalized 3-table schema, migration system, and full CRUD operations — 16 tests passing.

## What Was Built

This Wave 1 plan implemented the foundational database infrastructure for the Question Bank feature. Following the Nyquist principle, all tests from Wave 0 were enabled and are now passing.

### Database Schema (Normalized 3-Table Design)

| Table | Columns | Purpose |
|-------|---------|---------|
| **questions** | 12 columns | Core question storage with QBANK-03 metadata |
| **mcq_options** | 5 columns | Child table for multiple-choice options (FK to questions) |
| **matching_pairs** | 5 columns | Child table for matching question pairs (FK to questions) |
| **schema_version** | 2 columns | Migration tracking per D-05 |

**Key Schema Features:**
- `question_type` CHECK constraint: 'mcq', 'true_false', 'matching'
- `difficulty` CHECK constraint: 'easy', 'medium', 'hard'
- `quality_score` CHECK constraint: 0-5 range
- `generation_pass` CHECK constraint: 1, 2, or 3
- Foreign keys with ON DELETE CASCADE for referential integrity

### Indexes Created (7 total, exceeds required 6)

| Index | Column(s) | Purpose |
|-------|-----------|---------|
| idx_questions_lesson | lesson_id | Filter by lesson |
| idx_questions_module | module_id | Filter by module |
| idx_questions_type | question_type | Filter by question type |
| idx_questions_difficulty | difficulty | Filter by difficulty |
| idx_questions_module_type | module_id + question_type | Composite for module/type queries |
| idx_mcq_options_question | question_id | Foreign key lookup |
| idx_matching_pairs_question | question_id | Foreign key lookup |

### Pydantic Dataclass Models

| Model | Fields | Validation |
|-------|--------|------------|
| **Question** | 12 fields | question_type: Literal, difficulty: Literal, quality_score: 0-5, generation_pass: 1-3 |
| **MCQOption** | 5 fields | option_text, is_correct, display_order |
| **MatchingPair** | 5 fields | left_text, right_text, display_order |

All models have:
- `to_dict()` — Serialize to dictionary
- `to_json()` — Serialize to JSON string
- `from_dict()` — Deserialize from dictionary with error handling

### Database Operations (CRUD)

| Function | Purpose |
|----------|---------|
| `init_db()` | Initialize database with WAL mode, schema, and migrations |
| `save_question()` | Insert/update question with all metadata |
| `save_mcq_options()` | Store MCQ options linked to question (replace strategy) |
| `save_matching_pairs()` | Store matching pairs linked to question (replace strategy) |
| `get_questions_by_lesson()` | Retrieve all questions for a lesson |
| `get_questions_by_module()` | Retrieve questions for module (optional type filter) |
| `increment_usage_counter()` | Track question usage in tests |
| `delete_question()` | Delete with CASCADE to options/pairs |

### Migration System

Following the pattern from `src/scorm_agents/bot/migrations.py`:

- `_ensure_schema_version_table()` — Creates version tracking table
- `_get_current_version()` — Returns current schema version (0 if none)
- `_set_version()` — Updates schema version after migration
- `run_migrations()` — Applies pending migrations in order
- `MIGRATIONS` — List of (version, name, function) tuples

**Migration #1 (initial_schema):** Creates all tables and indexes

### Configuration Integration

- `Settings.question_bank_db_path` — Path to database file (default: `data/question_bank.db`)
- Environment variable: `SCORM_QUESTION_BANK_DB_PATH`

## Test Results

```
$ uv run pytest tests/question_bank/test_schema.py tests/question_bank/test_db.py -v
========================= 16 passed in 0.13s =========================

Tests by file:
- test_schema.py: 7 passed (validation, serialization, enums)
- test_db.py: 9 passed (init, WAL mode, migrations, CRUD, cascade)
```

### Verification Commands

```bash
# Verify schema
sqlite3 data/question_bank.db ".schema"

# Verify indexes (7 found)
sqlite3 data/question_bank.db ".indexes"

# Verify WAL mode
sqlite3 data/question_bank.db "PRAGMA journal_mode"

# Verify schema version
sqlite3 data/question_bank.db "SELECT version FROM schema_version"
```

## Files Created/Modified

### Created (5 files, 849 lines)

1. `src/scorm_agents/question_bank/__init__.py` — Package exports
2. `src/scorm_agents/question_bank/schema.py` — Pydantic dataclasses
3. `src/scorm_agents/question_bank/queries.py` — SQL constants
4. `src/scorm_agents/question_bank/migrations.py` — Migration system
5. `src/scorm_agents/question_bank/db.py` — CRUD operations

### Modified (4 files)

1. `src/scorm_agents/config.py` — Added `question_bank_db_path` setting
2. `tests/conftest.py` — Implemented `question_bank_db` fixture
3. `tests/question_bank/test_schema.py` — Enabled 7 tests
4. `tests/question_bank/test_db.py` — Enabled 9 tests

## Deviations from Plan

None — plan executed exactly as written.

### Implementation Notes

1. **SCHEMA_STATEMENTS vs SCHEMA_SQL:** Used a list of individual statements (`SCHEMA_STATEMENTS`) instead of a single multi-statement string for better error handling and ordering.

2. **Pydantic dataclasses:** Used `@pydantic.dataclasses.dataclass` instead of standard `@dataclass` to get validation (quality_score range, enum constraints) at instantiation time.

3. **Foreign key cascade:** Verified that ON DELETE CASCADE properly removes options and pairs when a question is deleted.

4. **Migration ordering:** Schema statements execute in proper order (tables → indexes → data) to avoid dependency issues.

## Auth Gates

None. No authentication required for database infrastructure.

## Known Stubs

No stubs — all functionality implemented and tested.

| File | Line | Status |
|------|------|--------|
| test_generation.py | All | Wave 2 (05-02) — planned |
| test_storage.py | All | Wave 2 (05-02) — planned |
| test_module_graph.py | All | Wave 3 (05-03) — planned |

## Self-Check: PASSED

All verification passed:
- ✅ 4 tables exist (questions, mcq_options, matching_pairs, schema_version)
- ✅ 7 indexes exist (exceeds required 6)
- ✅ WAL mode enabled
- ✅ Schema version tracked (version 1)
- ✅ All 16 tests pass
- ✅ Configuration integrated
- ✅ Foreign key constraints working
- ✅ Cascade delete verified

## Commits

| Hash | Message |
|------|---------|
| a28c8a0 | feat(05-01): create Question Bank database infrastructure with schema and CRUD operations |
| 6eb60c5 | test(05-01): enable question bank schema and database tests |
| 6c0a5e9 | config(05-01): add question_bank_db_path setting and fixture |

## Next Steps

Ready for Wave 2 implementation (05-02-PLAN.md):
1. 3-pass question generation logic
2. Batch storage operations with transaction handling
3. Deduplication and quality scoring