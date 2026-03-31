---
phase: 04
plan: 01
type: execute
subsystem: bot
tags: [database, migration, guidance, infrastructure]
dependency_graph:
  requires: []
  provides: [04-02, 04-03, 04-04]
  affects: [GUID-03, GUID-08]
tech_stack:
  added: [sqlite-migrations, pydantic-models]
  patterns: [idempotent-migrations, dynamic-sql-build, optional-field-defaults]
key_files:
  created: []
  modified:
    - src/scorm_agents/bot/migrations.py
    - src/scorm_agents/bot/models.py
    - src/scorm_agents/bot/db.py
    - src/scorm_agents/config.py
    - .env.example
decisions:
  - "Follow idempotent migration pattern per Migration #1"
  - "Extend jobs table vs separate table per D-24 revision"
  - "Dynamic SET clause building for update_job_proposed_structure"
  - "Use Field() aliases for environment variable mapping"
metrics:
  duration: "25 minutes"
  completed_date: "2026-03-31"
  tasks_completed: 4
  files_modified: 5
---

# Phase 04 Plan 01: Database and Infrastructure Summary

**One-liner:** Created foundational database schema and configuration infrastructure for user guidance workflow with Migration #2, extended Job model, database helper functions, and guidance limit settings.

---

## What Was Built

### 1. Migration #2 — Guidance Columns
**File:** `src/scorm_agents/bot/migrations.py`

Added `_migration_002_add_guidance_columns()` function that adds four columns to the `jobs` table:

| Column | Type | Default | Purpose |
|--------|------|---------|---------|
| `user_guidance` | TEXT | NULL | Stores raw user guidance text |
| `proposed_structure` | TEXT | NULL | JSON string of CourseStructure from Architect Agent |
| `structure_approved` | BOOLEAN | 0 | Approval flag for proposed structure |
| `structure_iteration` | INTEGER | 0 | Modification round counter (0-3) |

**Pattern:** Idempotent checks per column using `pragma_table_info('jobs')` — safe to run multiple times.

### 2. Extended Job Model
**File:** `src/scorm_agents/bot/models.py`

Added four Pydantic fields to the `Job` class:

```python
user_guidance: str | None = None          # Raw guidance text from user
proposed_structure: str | None = None     # JSON string of CourseStructure
structure_approved: bool = False          # True if user approved
structure_iteration: int = 0              # Modification round counter (0-3)
```

All fields have default values for backward compatibility with existing jobs.

### 3. Database Helper Functions
**File:** `src/scorm_agents/bot/db.py`

Two new async functions for proposed structure CRUD:

**`update_job_proposed_structure(db, job_id, **kwargs)`**
- Updates any combination of guidance fields
- Uses dynamic SET clause building (only updates provided fields)
- Supports: `proposed_structure`, `structure_approved`, `structure_iteration`, `user_guidance`

**`get_job_proposed_structure(db, job_id) -> tuple | None`**
- Returns `(proposed_structure, is_approved, iteration_count, user_guidance)`
- Returns `None` if job not found

**`_row_to_job()` updated**
- Now includes all four new columns when converting database rows to `Job` objects
- Uses conditional checks for backward compatibility (columns may not exist on old rows)

### 4. Settings Configuration
**File:** `src/scorm_agents/config.py`, `.env.example`

Added three configuration fields:

| Setting | Default | Environment Variable | Description |
|---------|---------|---------------------|-------------|
| `max_guidance_length` | 2000 | `SCORM_MAX_GUIDANCE_LENGTH` | Maximum characters for user guidance text |
| `max_structure_iterations` | 3 | `SCORM_MAX_STRUCTURE_ITERATIONS` | Maximum rounds of structure modifications (per D-17) |
| `structure_timeout` | 60 | `SCORM_STRUCTURE_TIMEOUT` | Seconds before showing "Still working..." message (per D-29) |

---

## Commits

| Hash | Description |
|------|-------------|
| e62e1a8 | feat(04-01): add migration #2 for guidance columns |
| f6144b4 | feat(04-01): extend Job model with guidance fields |
| 6b67e73 | feat(04-01): add database helper functions for proposed structures |
| 9e080fd | feat(04-01): add guidance limit configuration settings |

---

## Requirements Satisfied

- **GUID-03:** Support "review and approve" workflow for Architect Agent proposals — Database schema in place
- **GUID-08:** Support up to 3 iterations of structure modifications before auto-approve — `max_structure_iterations` configuration

---

## Deviations from Plan

**None.** Plan executed exactly as written.

---

## Self-Check: PASSED

- [x] Migration #2 function exists and is registered in MIGRATIONS list
- [x] Job model has all four guidance fields with proper types and defaults
- [x] Database helper functions exist and are importable
- [x] `_row_to_job` converts all new database columns to Job model
- [x] Settings class has all three guidance limit fields
- [x] `.env.example` documents the new configuration variables

---

## Next Steps

This plan provides the foundational infrastructure for:
- **Plan 04-02:** FSM states and guidance collection handlers
- **Plan 04-03:** Review and modification workflow
- **Plan 04-04:** Integration and testing

The database schema is ready for storing user guidance and tracking structure approval workflow.
