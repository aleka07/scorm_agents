# Phase 5: Question Bank Infrastructure - Context

**Gathered:** 2026-04-03
**Status:** Ready for planning

<domain>
## Phase Boundary

Database schema design, 3-pass question generation implementation, and pipeline sequencing for assessment SCOs. Creates the foundational infrastructure for Question Bank with SQLite storage, multi-pass generation strategy, and sequential module test coordination.

**Requirements covered:** QBANK-01, QBANK-02, QBANK-03, PIPE-01, PIPE-02

</domain>

<decisions>
## Implementation Decisions

### Database Schema

- **D-01:** Normalized schema with 3 tables (questions, mcq_options, matching_pairs) — strict typing, follows existing SQLite patterns in bot layer
- **D-02:** Full indexes on 4 fields: lesson_id, module_id, question_type, difficulty — for efficient filtering during question selection
- **D-03:** No learning_objective_id field — simpler schema, relationship through lesson_id only
- **D-04:** Separate database file: `question_bank.db` (not mixed with bot.db) — cleaner separation of concerns
- **D-05:** Migration system required for question_bank.db — follows bot.db migration pattern for safe schema evolution

### 3-Pass Question Generation Strategy

- **D-06:** Iterative approach — each pass sees previous questions to avoid duplication:
  - Pass 1: lesson content only → generates questions
  - Pass 2: lesson + pass 1 questions → generates unique variations
  - Pass 3: lesson + pass 1 + pass 2 questions → generates final variations
- **D-07:** Each pass generates ALL question types (MCQ, True/False, Matching)
  - MCQ: 3-5 per pass → 9-15 total per lesson
  - True/False: 2-3 per pass → 6-9 total per lesson
  - Matching: 1-2 per pass → 3-6 total per lesson
- **D-08:** No Bloom taxonomy levels stored — natural variation through iterative generation

### Pipeline Sequencing

- **D-09:** Module as sub-graph pattern — minimal changes to existing code
  - Each module = mini-pipeline: lessons parallel → module test sequential
  - Existing lesson processing code unchanged
  - New `process_module()` wrapper coordinates within-module flow
- **D-10:** Module tests wait for all lessons in module via LangGraph state tracking

### Migration Strategy

- **D-11:** Separate database file (question_bank.db) alongside existing bot.db
- **D-12:** Full migration system with schema versioning — protects generated question data from schema changes

### the agent's Discretion

- Exact SQL schema column types and constraints
- Specific index types (B-tree, etc.)
- Migration tool implementation details (alembic-style vs custom)
- LangGraph state field naming for lesson completion tracking
- Error handling strategy for failed question generation in a pass

</decisions>

<canonical_refs>
## Canonical References

**Downstream agents MUST read these before planning or implementing.**

### Question Bank Requirements
- `.planning/REQUIREMENTS.md` § QBANK-01 — SQLite table schema requirements
- `.planning/REQUIREMENTS.md` § QBANK-02 — 3-pass generation requirements
- `.planning/REQUIREMENTS.md` § QBANK-03 — Question storage metadata requirements
- `.planning/REQUIREMENTS.md` § PIPE-01 — Sequential module question generation
- `.planning/REQUIREMENTS.md` § PIPE-02 — Real tests only (no mocks)

### Existing Database Patterns
- `.planning/codebase/STRUCTURE.md` § Bot Layer — SQLite usage in `src/scorm_agents/bot/db.py`
- `.planning/codebase/CONVENTIONS.md` § Database Fixtures — Async SQLite patterns with aiosqlite

### Assessment System (to extend)
- `src/scorm_agents/assessment/agent.py` — Current single-pass generation logic
- `src/scorm_agents/assessment/schema.py` — MCQ, True/False, Matching dataclasses
- `src/scorm_agents/pipeline.py` — Current parallel lesson processing with LangGraph

### Pipeline Architecture
- `.planning/codebase/ARCHITECTURE.md` § Data Flow — PipelineState/LessonState patterns
- `.planning/codebase/ARCHITECTURE.md` § Agent Layer — Assessment generator integration

</canonical_refs>

<code_context>
## Existing Code Insights

### Reusable Assets

- **SQLite pattern from bot layer** (`src/scorm_agents/bot/db.py`, `src/scorm_agents/bot/migrations.py`):
  - aiosqlite async database operations
  - Migration system with version tracking
  - Schema initialization patterns
  - Can be adapted for question_bank.db

- **Assessment generation** (`src/scorm_agents/assessment/agent.py`):
  - `generate_lesson_assessment()` function — extend to 3-pass
  - `_validate_assessment()` — validation logic reusable
  - JSON schema for guided generation already defined

- **Pipeline state management** (`src/scorm_agents/pipeline.py`):
  - `PipelineState` TypedDict with fan-in reducers
  - `distribute_lessons()` Send API pattern
  - Module-level coordination can wrap existing lesson distribution

### Established Patterns

- **LangGraph orchestration:** Parallel fan-out via Send API, fan-in via Annotated reducers
- **Pydantic/JSON serialization:** All data models use `.to_dict()` / `.from_dict()` patterns
- **Async/await throughout:** All database and LLM operations are async
- **Retry decorators:** `@retry_async` for transient failures

### Integration Points

- **Database initialization:** Add question_bank.db init to bot startup or pipeline entry
- **Assessment generation:** Extend existing `generate_lesson_assessment()` to 3-pass with iteration
- **Pipeline flow:** Insert module test generation after lesson distribution completes per module
- **Pipeline state:** Add module completion tracking fields to PipelineState

</code_context>

<specifics>
## Specific Ideas

- Iterative generation where each pass sees previous questions — natural deduplication
- Question Bank: 18-30 questions per lesson (9-15 MCQ + 6-9 TF + 3-6 Matching)
- Module as sub-graph to minimize changes to existing parallel lesson processing
- Separate database file for clean separation from bot persistence layer

</specifics>

<deferred>
## Deferred Ideas

- Question deduplication via semantic similarity (0.85 threshold) — belongs to Phase 7 (QBANK-04, QBANK-05)
- Random question selection algorithm — Phase 7
- Quality scoring and filtering — Phase 6 (PIPE-03)
- Final test generation drawing from all modules — Phase 7 (SCO-03)
- Separate SCO types and manifest structure — Phases 6-7 (SCO-01 to SCO-06)
- LMS integration testing — Phase 8 (TEST-11)

### Reviewed Todos (not folded)

None — no pending todos matched Phase 5 scope.

</deferred>

---

*Phase: 05-question-bank-infrastructure*
*Context gathered: 2026-04-03*
