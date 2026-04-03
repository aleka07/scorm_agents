---
gsd_state_version: 1.0
milestone: v1.3
milestone_name: "Question Bank & Assessment SCOs"
current_phase: 5
current_plan: 1
status: in-progress
last_updated: "2026-04-03T07:41:00Z"
progress:
  total_phases: 4
  completed_phases: 0
  total_plans: 11
  completed_plans: 1
---

# State: SCORM Agents — v1.3 Question Bank & Assessment SCOs

**Milestone:** v1.3 Question Bank & Assessment SCOs
**Current Phase:** 5 (Question Bank Infrastructure)
**Current Plan:** 00 (Wave 0 Test Stubs)
**Last Updated:** 2026-04-03T07:41:00Z
**Status:** In Progress — Plan 00 complete, ready for Plan 01

---

## Milestone Overview

**Goal:** Implement Question Bank with 3-pass question generation, separate Assessment SCOs (LessonSCO, ModuleTestSCO, FinalTestSCO), and updated SCORM 1.2 packaging.

**Key Deliverables:**
1. SQLite Question Bank with 3-pass generation storage
2. Separate SCO types: content-only lessons, module tests, final test
3. mastery_score=80% for all assessments
4. Random question selection from bank
5. Updated manifest structure with SCO hierarchy
6. Navigation removal from lesson templates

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

None. Milestone initialized. Ready to begin Phase 5 planning.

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

---

## Active Work

- ✅ Plan 05-00 Complete: Wave 0 test stubs established
- ⏳ Plan 05-01 Ready: Question Bank database schema (next)

## Next Actions

1. ✅ **COMPLETED:** Plan 05-00 Wave 0 test stubs
2. ⏳ **NEXT:** Execute Plan 05-01: Question Bank schema and database operations
3. ⏳ Execute Plan 05-02: 3-pass question generation implementation
4. ⏳ Execute Plan 05-03: Pipeline integration and sequencing

---

## Decisions Log

| Date | Decision | Rationale | Status |
|------|----------|-----------|--------|
| 2026-04-03 | Initialize v1.3 milestone | User request for Question Bank and separate SCOs | 📝 Planned |
| 2026-04-03 | Separate SCOs for assessments | Enables independent LMS tracking, SCORM best practice | 📝 Planned |
| 2026-04-03 | 3-pass question generation | Ensures coverage and variety | 📝 Planned |
| 2026-04-03 | SQLite for Question Bank | Existing infrastructure, no new deps | 📝 Planned |
| 2026-04-03 | mastery_score=80% | Standard corporate training threshold | 📝 Planned |
| 2026-04-03 | Remove lesson navigation | LMS provides navigation, reduces complexity | 📝 Planned |
| 2026-04-03 | Nyquist validation enabled | Wave 0 test stubs before implementation | ✅ Implemented |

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
| Database migration conflicts | Medium | Low | Test brownfield paths thoroughly |
| LMS compatibility with separate SCOs | High | Medium | Early testing in Chamilo, fallback to combined SCO |
| Question bank storage bloat | Medium | Low | Pruning strategy for old variations |
| Sequential pipeline deadlock | High | Low | Careful LangGraph state management |

---

## Project Reference

See: `.planning/PROJECT.md` (updated 2026-04-03)
See: `.planning/REQUIREMENTS.md` (v1.3 requirements defined)
See: `.planning/ROADMAP.md` (phases 5-8 planned)

**Core value:** Users receive SCORM courses with comprehensive assessment coverage via Question Bank, separate SCO types for lessons and assessments, and randomized test generation.

---

*State tracking for GSD workflow*
*Last updated: 2026-04-03*
