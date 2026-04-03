---
gsd_state_version: 1.0
milestone: v1.3
milestone_name: Question Bank & Assessment SCOs
current_phase: 06
current_plan: 3
status: executing
last_updated: "2026-04-03T09:24:00Z"
progress:
  total_phases: 4
  completed_phases: 1
  total_plans: 9
  completed_plans: 7
---

# State: SCORM Agents — v1.3 Question Bank & Assessment SCOs

**Milestone:** v1.3 Question Bank & Assessment SCOs
**Current Phase:** 06
**Current Plan:** 2
**Last Updated:** 2026-04-03T14:00:00Z
**Status:** Executing Phase 06 (Plan 06-01 Complete)

---

## Milestone Overview

**Goal:** Implement Question Bank with 3-pass question generation, separate Assessment SCOs (LessonSCO, ModuleTestSCO, FinalTestSCO), and updated SCORM 1.2 packaging.

**Key Deliverables:**

1. ✅ SQLite Question Bank with 3-pass generation storage — Phase 5 Wave 1 & 2 complete
2. ✅ 3-pass question generation with context accumulation — Phase 5 Wave 2 complete
3. ✅ Batch storage operations with metadata — Phase 5 Wave 2 complete
4. ⏳ Separate SCO types: content-only lessons, module tests, final test
5. ⏳ mastery_score=80% for all assessments
6. ⏳ Random question selection from bank
7. ⏳ Updated manifest structure with SCO hierarchy
8. ✅ Navigation removal from lesson templates (06-01)

---

## Phase Status

| Phase | Name | Status | Started | Completed |
|-------|------|--------|---------|-----------|
| 5 | Question Bank Infrastructure | ✅ Complete | 2026-04-03 | 2026-04-03 |
| 6 | SCO Types & Templates | 🔄 In Progress | 2026-04-03 | — |
| 7 | Manifest & Assessment Integration | 📝 Planned | — | — |
| 8 | Testing & Validation | 📝 Planned | — | — |

---

## Current Blockers

None. Plan 06-03 complete. Ready for Plan 06-02 (Test Template) or Phase 7 (Manifest & Assessment Integration).

---

## Completed Work

### Plan 06-03: Question Quality Scoring Integration (Completed 2026-04-03)

**Summary:** Implemented LLM-based quality scoring (1-5 scale) during 3rd pass of question generation, storing scores in Question Bank per PIPE-03 requirement. Quality scores are informational only, not used for filtering per D-14.

**Files Created:**

- `tests/assessment/test_quality_score.py` — 13 tests for quality score functionality (189 lines)

**Files Modified:**

- `src/scorm_agents/assessment/schema.py` — quality_score field in dataclasses and JSON schema (+45/-3)
- `src/scorm_agents/assessment/generator.py` — Quality rating prompt, parsing, and storage (+153/-103)

**Commits:**

- `5511085` — test(06-03): add quality_score support to assessment schema per PIPE-03
- `5d354d6` — feat(06-03): add quality rating prompt to 3rd pass generation per D-12, D-13
- `61f0d45` — feat(06-03): parse and store quality scores from LLM responses per PIPE-03

**Requirements Covered:** PIPE-03 (complete), D-12 (complete), D-13 (complete), D-14 (complete), D-15 (complete)

**Verification:**

- ✅ 13 quality score tests pass
- ✅ All 35 assessment + question bank tests pass
- ✅ ASSESSMENT_RESPONSE_FORMAT includes quality_score (1.0-5.0 range)
- ✅ QUALITY_RATING_PROMPT includes 1-5 scale with criteria (5 = Excellent, etc.)
- ✅ Pass 3 includes quality rating in prompt
- ✅ quality_score parsed from LLM responses and stored in Question.quality_score
- ✅ Passes 1-2 use default 3.0, Pass 3 uses actual LLM-rated scores

### Plan 06-01: Remove Navigation from Lesson Template (Completed 2026-04-03)

**Summary:** Converted lesson.html.j2 to content-only LessonSCO template with no internal navigation, relying exclusively on LMS-provided navigation per SCO-01, TMPL-01, and TMPL-03 requirements.

**Files Modified:**

- `src/scorm_agents/scorm/templates/lesson.html.j2` — Removed navigation bar (17 lines deleted)
- `src/scorm_agents/scorm/renderer.py` — Removed prev/next params and _compute_global_lesson_number (60 lines deleted)
- `src/scorm_agents/scorm/static/style.css` — Removed nav CSS rules (48 lines deleted)

**Commits:**

- `087250c` — feat(06-01): remove navigation from lesson.html.j2 template
- `b430d86` — feat(06-01): remove navigation parameters from renderer.py
- `0739f09` — feat(06-01): remove navigation CSS styles from style.css

**Requirements Covered:** SCO-01 (complete), TMPL-01 (complete), TMPL-03 (complete)

**Verification:**

- ✅ Navigation references: 0 matches in all three files
- ✅ SCORM API calls preserved: init, setStatus, finish all present
- ✅ Python syntax validated (py_compile passed)
- ✅ CSS braces balanced (96 open / 96 close)

### Plan 05-02: 3-Pass Question Generation & Storage (Completed 2026-04-03)

**Summary:** Implemented 3-pass iterative question generation with context accumulation and batch storage per QBANK-02, QBANK-03.

**Files Created:**

- `src/scorm_agents/assessment/generator.py` — 3-pass iterative generator (490 lines)
- `src/scorm_agents/question_bank/storage.py` — Batch storage with metadata (318 lines)
- `src/scorm_agents/pipeline/states.py` — Extended pipeline states (62 lines)

**Files Modified:**

- `tests/conftest.py` — Added `sample_lesson_content` fixture
- `tests/question_bank/test_generation.py` — Enabled 12 generation tests
- `tests/question_bank/test_storage.py` — Enabled 10 storage tests

**Commits:**

- `b123441` — feat(05-02): implement 3-pass iterative question generation with context accumulation
- `5eaadae` — feat(05-02): implement batch question storage with metadata per QBANK-03
- `632c759` — feat(05-02): add extended pipeline states with generation tracking
- `ec36bb2` — test(05-02): enable and implement 22 question bank tests

**Requirements Covered:** QBANK-02 (complete), QBANK-03 (complete)

**Verification:**

- ✅ 22 tests pass (pytest tests/question_bank/test_generation.py tests/question_bank/test_storage.py)
- ✅ 3-pass generator produces 18-30 questions per lesson (9-15 MCQ, 6-9 TF, 3-6 Matching)
- ✅ Context accumulation verified: prompts include previous question excerpts
- ✅ All QBANK-03 metadata fields populated (lesson_id, module_id, difficulty, quality_score, generation_pass)
- ✅ Storage normalized: Options in mcq_options table, pairs in matching_pairs table
- ✅ No exact duplicates in final question set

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
- ✅ Plan 05-02 Complete: 3-pass question generation & batch storage
- ✅ Plan 06-01 Complete: Navigation removal from lesson templates
- ✅ Plan 06-03 Complete: Question quality scoring integration
- ⏳ **NEXT:** Plan 06-02: Test template creation (ModuleTestSCO)

## Next Actions

1. ✅ **COMPLETED:** Plan 05-00 Wave 0 test stubs
2. ✅ **COMPLETED:** Plan 05-01 Database infrastructure
3. ✅ **COMPLETED:** Plan 05-02 3-pass question generation
4. ✅ **COMPLETED:** Plan 06-01 Navigation removal from lessons
5. ✅ **COMPLETED:** Plan 06-03 Quality scoring integration
6. ⏳ **NEXT:** Execute Plan 06-02: Test template creation

---

## Decisions Log

| Date | Decision | Rationale | Status |
|------|----------|-----------|--------|
| 2026-04-03 | Iterative 3-pass (not parallel) | Context accumulation requires sequential generation per D-06 | ✅ Implemented (05-02) |
| 2026-04-03 | Exact deduplication only | Semantic similarity deferred to Phase 7 (0.85 threshold) | ✅ Implemented (05-02) |
| 2026-04-03 | Quality score placeholder (3.0) | LLM-rated scoring in Phase 6 per PIPE-03 | ✅ Implemented (05-02) |
| 2026-04-03 | Initialize v1.3 milestone | User request for Question Bank and separate SCOs | 📝 Planned |
| 2026-04-03 | Separate SCOs for assessments | Enables independent LMS tracking, SCORM best practice | 📝 Planned |
| 2026-04-03 | 3-pass question generation | Ensures coverage and variety | 📝 Planned |
| 2026-04-03 | SQLite for Question Bank | Existing infrastructure, no new deps | ✅ Implemented (05-01) |
| 2026-04-03 | mastery_score=80% | Standard corporate training threshold | 📝 Planned |
| 2026-04-03 | Remove lesson navigation | LMS provides navigation, reduces complexity | ✅ Implemented (06-01) |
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
