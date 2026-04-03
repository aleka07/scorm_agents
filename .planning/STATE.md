---
gsd_state_version: 1.0
milestone: v1.3
milestone_name: "Question Bank & Assessment SCOs"
current_phase: 5
current_plan: 2
status: in-progress
last_updated: "2026-04-03T12:00:00Z"
progress:
  total_phases: 4
  completed_phases: 0
  total_plans: 11
  completed_plans: 2
---

# State: SCORM Agents — v1.3 Question Bank & Assessment SCOs

**Milestone:** v1.3 Question Bank & Assessment SCOs
**Current Phase:** 5 (Question Bank Infrastructure)
**Current Plan:** 02 (3-Pass Question Generation — Wave 2)
**Last Updated:** 2026-04-03T12:00:00Z
**Status:** In Progress — Plan 01 complete, ready for Plan 02

---

## Milestone Overview

**Goal:** Implement Question Bank with 3-pass question generation, separate Assessment SCOs (LessonSCO, ModuleTestSCO, FinalTestSCO), and updated SCORM 1.2 packaging.

**Key Deliverables:**
1. ✅ SQLite Question Bank with 3-pass generation storage — Phase 5 Wave 1 complete
2. ⏳ 3-pass question generation implementation — Phase 5 Wave 2 next
3. ⏳ Batch storage operations with metadata
4. ⏳ Separate SCO types: content-only lessons, module tests, final test
5. ⏳ mastery_score=80% for all assessments
6. ⏳ Random question selection from bank
7. ⏳ Updated manifest structure with SCO hierarchy
8. ⏳ Navigation removal from lesson templates

---

## Phase Status

| Phase | Name | Status | Started | Completed |
|-------|------|--------|---------|-----------|
| 5 | Question Bank Infrastructure | 🔄 In Progress | 2026-04-03 | — |
| 6 | SCO Types & Templates | 📝 Planned | — | — |
| 7 | Manifest & Assessment Integration | 📝 Planned | — | — |
| 8 | Testing & Validation | 📝 Planned | — | — |

---

## Current Blockers

None. Plan 05-01 complete. Ready to begin Plan 05-02 (3-pass generation).

---

## Completed Work

### Plan 05-00: Wave 0 Test Stubs (Completed 2026-04-03)

**Summary:** Created 51 test stubs across 11 files establishing Nyquist validation scaffolding.

**Files Created:**
- `tests/question_bank/__init__.py` — Package marker
- `tests/question_bank/test_schema.py` — 7 schema validation stubs (QBANK-01)
- `tests/question_bank/test_db.py` — 9 database operation stubs (QBANK-01)
- `tests/question_bank/test_generation.py` — 10 generation stubs (QBANK-02)
- `tests/question_bank/test_storage.py` — 9 storage stubs (QBANK-03)
- `tests/pipeline/__init__.py` — Package marker
- `tests/pipeline/test_module_graph.py` — 6 sub-graph stubs (PIPE-01)
- `tests/pipeline/test_pipeline_integration.py` — 6 integration stubs (PIPE-01)
- `tests/e2e/__init__.py` — Package marker
- `tests/e2e/test_question_pipeline.py` — 4 E2E stubs (PIPE-02)

**Files Modified:**
- `tests/conftest.py` — Added question bank fixtures (+54 lines)

**Commits:**
- `3d4c8f9` — test(05-00): create question bank test stubs for schema and database
- `eb78e7f` — test(05-00): create generation and storage test stubs
- `b1335c6` — test(05-00): create pipeline, e2e test stubs and conftest fixtures

**Requirements Covered:** QBANK-01, QBANK-02, QBANK-03, PIPE-01, PIPE-02

**Verification:** 51 tests collected, 100% skipped as expected for stubs

### Plan 05-01: Wave 1 Database Infrastructure (Completed 2026-04-03)

**Summary:** Created complete Question Bank database layer with normalized 3-table schema, migration system, and full CRUD operations.

**Files Created:**
- `src/scorm_agents/question_bank/__init__.py` — Package exports (23 lines)
- `src/scorm_agents/question_bank/schema.py` — Pydantic dataclasses (153 lines)
- `src/scorm_agents/question_bank/queries.py` — SQL constants (102 lines)
- `src/scorm_agents/question_bank/migrations.py` — Migration system (130 lines)
- `src/scorm_agents/question_bank/db.py` — CRUD operations (321 lines)

**Files Modified:**
- `src/scorm_agents/config.py` — Added `question_bank_db_path` setting
- `tests/conftest.py` — Implemented `question_bank_db` fixture
- `tests/question_bank/test_schema.py` — Enabled 7 schema tests
- `tests/question_bank/test_db.py` — Enabled 9 database tests

**Commits:**
- `a28c8a0` — feat(05-01): create Question Bank database infrastructure
- `6eb60c5` — test(05-01): enable question bank schema and database tests
- `6c0a5e9` — config(05-01): add question_bank_db_path setting and fixture

**Requirements Covered:** QBANK-01 (complete)

**Verification:**
- ✅ 16 tests pass (pytest tests/question_bank/test_schema.py tests/question_bank/test_db.py)
- ✅ 4 tables exist (questions, mcq_options, matching_pairs, schema_version)
- ✅ 7 indexes created (exceeds required 6)
- ✅ WAL mode enabled
- ✅ Schema version tracked (migration #1 applied)
- ✅ Foreign key cascade delete functional

---

## Active Work

- ✅ Plan 05-00 Complete: Wave 0 test stubs established
- ✅ Plan 05-01 Complete: Question Bank database infrastructure
- ⏳ **NEXT:** Plan 05-02: 3-pass question generation implementation
- ⏳ Plan 05-03: Pipeline integration and sequencing

## Next Actions

1. ✅ **COMPLETED:** Plan 05-00 Wave 0 test stubs
2. ✅ **COMPLETED:** Plan 05-01 Database infrastructure
3. ⏳ **NEXT:** Execute Plan 05-02: 3-pass question generation
4. ⏳ Execute Plan 05-03: Pipeline integration

---

## Decisions Log

| Date | Decision | Rationale | Status |
|------|----------|-----------|--------|
| 2026-04-03 | Initialize v1.3 milestone | User request for Question Bank and separate SCOs | 📝 Planned |
| 2026-04-03 | Separate SCOs for assessments | Enables independent LMS tracking, SCORM best practice | 📝 Planned |
| 2026-04-03 | 3-pass question generation | Ensures coverage and variety | 📝 Planned |
| 2026-04-03 | SQLite for Question Bank | Existing infrastructure, no new deps | ✅ Implemented (05-01) |
| 2026-04-03 | mastery_score=80% | Standard corporate training threshold | 📝 Planned |
| 2026-04-03 | Remove lesson navigation | LMS provides navigation, reduces complexity | 📝 Planned |
| 2026-04-03 | Nyquist validation enabled | Wave 0 test stubs before implementation | ✅ Implemented |
| 2026-04-03 | SCHEMA_STATEMENTS list vs SQL string | Better error handling and ordering control | ✅ Implemented (05-01) |

---

## Open Questions

| Question | Context | Priority |
|----------|---------|----------|
| Parallel vs sequential trade-offs? | Module tests need lessons complete first | High — Phase 5 |
| Deduplication strategy? | Semantic similarity vs exact match | Medium — Phase 7 |
| Question quality scoring? | Filter questions or just store scores? | Low — Phase 6 |
| RAG vs full-content for questions? | Context source for generation | Medium — Phase 5 |

---

## Risks & Mitigations

| Risk | Impact | Likelihood | Mitigation |
|------|--------|------------|------------|
| 3-pass generation time increase | High | Medium | Profile and optimize, consider parallel passes |
| Database migration conflicts | Medium | Low | Test brownfield paths thoroughly (05-01 complete) |
| LMS compatibility with separate SCOs | High | Medium | Early testing in Chamilo, fallback to combined SCO |
| Question bank storage bloat | Medium | Low | Pruning strategy for old variations |
| Sequential pipeline deadlock | High | Low | Careful LangGraph state management |

---

## Project Reference

See: `.planning/PROJECT.md` (updated 2026-04-03)
See: `.planning/REQUIREMENTS.md` (v1.3 requirements defined)
See: `.planning/ROADMAP.md` (phases 5-8 planned)
See: `.planning/phases/05-question-bank-infrastructure/05-01-SUMMARY.md` (this phase)

**Core value:** Users receive SCORM courses with comprehensive assessment coverage via Question Bank, separate SCO types for lessons and assessments, and randomized test generation.

---

*State tracking for GSD workflow*
*Last updated: 2026-04-03*
