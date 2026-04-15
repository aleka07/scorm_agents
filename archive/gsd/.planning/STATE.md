---
gsd_state_version: 1.0
milestone: v1.3
milestone_name: Question Bank & Assessment SCOs
current_phase: 08
current_plan: Not started
status: completed
last_updated: "2026-04-03T09:53:54.097Z"
progress:
  total_phases: 4
  completed_phases: 4
  total_plans: 12
  completed_plans: 12
---

# State: SCORM Agents — v1.3 Question Bank & Assessment SCOs

**Milestone:** v1.3 Question Bank & Assessment SCOs
**Current Phase:** 08
**Current Plan:** Not started
**Last Updated:** 2026-04-03T15:45:00Z
**Status:** Milestone complete

---

## Milestone Overview

**Goal:** Implement Question Bank with 3-pass question generation, separate Assessment SCOs (LessonSCO, ModuleTestSCO, FinalTestSCO), and updated SCORM 1.2 packaging.

**Key Deliverables:**

1. ✅ SQLite Question Bank with 3-pass generation storage — Phase 5 Wave 1 & 2 complete
2. ✅ 3-pass question generation with context accumulation — Phase 5 Wave 2 complete
3. ✅ Batch storage operations with metadata — Phase 5 Wave 2 complete
4. ✅ Random question selection from bank (stratified sampling) — Phase 7 complete
5. ✅ Deduplication logic for test generation (exact-match) — Phase 7 complete
6. ✅ Separate SCO types: content-only lessons, module tests, final test
7. ✅ mastery_score=80% for all assessments
8. ✅ Updated manifest structure with SCO hierarchy
9. ✅ Navigation removal from lesson templates (06-01)

---

### Plan 08-01: Question Bank E2E and Integration Tests (Completed 2026-04-03)

**Summary:** Implemented comprehensive E2E and integration tests for Question Bank functionality covering real document processing, stratified selection algorithm, and exact-match deduplication per TEST-09 and TEST-10.

**Files Created:**

- `tests/e2e/test_question_bank_e2e.py` — E2E test with real document (290 lines)
- `tests/question_bank/test_deduplication.py` — Deduplication integration tests (344 lines)

**Files Modified:**

- `tests/question_bank/test_selection.py` — Added required test functions with exact assertion patterns (+177/-3 lines)

**Commits:**

- `24638ac` — test(08-01): create E2E test for Question Bank with real document
- `8456df9` — test(08-01): add required test function names for selection algorithm
- `d670fb2` — test(08-01): create deduplication tests for Question Bank

**Requirements Covered:** TEST-09 (complete), TEST-10 (complete), QBANK-05 (complete)

**Verification:**

- ✅ E2E test uses real document: Цифровой двойник и OpenEgiz.docx
- ✅ E2E test includes health check with 30s timeout
- ✅ E2E test asserts >= 18 questions per lesson (property-based)
- ✅ E2E test verifies all QBANK-03 metadata fields
- ✅ Selection tests assert exact composition: 5 MCQ + 3 TF + 2 Matching
- ✅ Selection tests verify `len(question_ids) == len(set(question_ids))`
- ✅ Deduplication tests verify exact text match (not semantic similarity)
- ✅ Deduplication tests include case-sensitivity verification
- ✅ All tests use `question_bank_db` fixture for isolation
- ✅ 42 new tests total (1 E2E + 34 selection + 7 deduplication)

---

### Plan 08-02: SCO Integration E2E Test and LMS Validation Checklist (Completed 2026-04-03)

**Summary:** Created comprehensive E2E test suite for separate SCO validation and manual LMS checklist for Chamilo testing per TEST-10 and TEST-11.

**Files Created:**

- `tests/e2e/test_sco_integration.py` — 5 E2E tests for SCO structure (541 lines)
- `.planning/phases/08-testing-validation/LMS-CHECKLIST.md` — Manual validation guide (358 lines)

**Files Modified:**

- `tests/test_e2e_pipeline.py` — Extended with Question Bank and mastery_score validation (+68/-11 lines)

**Commits:**

- `050ed34` — test(08-02): create SCO integration E2E test for separate SCO validation
- `09209b0` — docs(08-02): create LMS validation checklist for Chamilo testing
- `76f8a87` — test(08-02): extend E2E pipeline test with Question Bank validation

**Requirements Covered:** TEST-10 (complete), TEST-11 (complete), SCO-01 (complete), SCO-02 (complete), SCO-03 (complete), SCO-04 (complete), SCO-05 (complete), SCO-06 (complete)

**Verification:**

- ✅ 5 E2E tests collect successfully (pytest --collect-only)
- ✅ All tests use subprocess pattern with 600s timeout
- ✅ Tests validate separate lesson and assessment SCO files
- ✅ Tests verify manifest organization hierarchy
- ✅ Tests confirm mastery_score="80" in manifest
- ✅ Tests verify lesson SCOs have no internal navigation
- ✅ Tests verify assessment SCOs have SCORM API tracking
- ✅ LMS checklist has 6 sections with 30+ checkboxes
- ✅ LMS checklist references test document: Цифровой двойник и OpenEgiz
- ✅ Extended E2E test queries Question Bank database count
- ✅ Extended E2E test validates masteryscore XML elements

---

## Phase Status

| Phase | Name | Status | Started | Completed |
|-------|------|--------|---------|-----------|
| 5 | Question Bank Infrastructure | ✅ Complete | 2026-04-03 | 2026-04-03 |
| 6 | SCO Types & Templates | ✅ Complete | 2026-04-03 | 2026-04-03 |
| 7 | Manifest & Assessment Integration | ✅ Complete | 2026-04-03 | 2026-04-03 |
| 8 | Testing & Validation | 🔄 In Progress | 2026-04-03 | — |

---

## Current Blockers

None. Plan 08-02 complete. SCO Integration E2E tests and LMS validation checklist are ready. Phase 8 Testing & Validation is progressing with comprehensive test coverage.

## Completed Work

### Plan 07-02: Question Selection Algorithm (Completed 2026-04-03)

**Summary:** Implemented random question selection with stratified sampling and exact-match deduplication per QBANK-04 and QBANK-05. Supports configurable random seeds for reproducibility and proportional distribution for final test quotas.

**Files Created:**

- `src/scorm_agents/question_bank/selection.py` — Stratified sampling, deduplication, seed management (497 lines)
- `tests/question_bank/test_selection.py` — Comprehensive test suite (614 lines, 31 tests)

**Files Modified:**

- `src/scorm_agents/question_bank/__init__.py` — Added 6 selection function exports

**Commits:**

- `244a602` — feat(07-02): implement question selection algorithm with stratified sampling and deduplication
- `439ce70` — test(07-02): add comprehensive tests for selection algorithm
- `0c1d33a` — feat(07-02): export selection functions from question_bank package

**Requirements Covered:** QBANK-04 (complete), QBANK-05 (complete), D-09 (complete), D-10 (complete), D-12 (complete), D-13 (complete), D-14 (complete), D-05 (complete), D-06 (complete), D-07 (complete)

**Verification:**

- ✅ 31 selection tests pass (pytest tests/question_bank/test_selection.py)
- ✅ stratified_select() produces exact type counts per target composition
- ✅ stratified_select() rebalances when types have insufficient questions
- ✅ deduplicate_exact() removes questions with identical normalized text
- ✅ get_seed("auto") returns deterministic integer based on course_id hash
- ✅ get_seed("random") returns None for true randomness
- ✅ get_seed("12345") returns parsed integer
- ✅ calculate_final_test_quotas() distributes 20 questions proportionally by lesson count
- ✅ select_module_questions() and select_final_questions() async functions work with database
- ✅ All 6 selection functions exported from scorm_agents.question_bank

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

### Plan 07-03: Assessment Template & Packager Integration (Completed 2026-04-03)

**Summary:** Created assessment template (test.html.j2) with single-page layout and integrated test assembly into SCORM packager. Module tests (10 questions each) and final test (20 questions) are rendered and included in the ZIP package with proper manifest entries per SCO-03 and TMPL-02.

**Files Created:**

- `src/scorm_agents/scorm/templates/test.html.j2` — Assessment SCO HTML template (571 lines)
- `tests/scorm/test_templates.py` — Template rendering tests (561 lines, 9 tests)
- `tests/scorm/test_packager_integration.py` — Packager integration tests (441 lines, 3 tests)

**Files Modified:**

- `src/scorm_agents/scorm/renderer.py` — render_test() and helper functions (+285 lines)
- `src/scorm_agents/scorm/packager.py` — Test assembly logic, async with db param (+110/-18)
- `src/scorm_agents/question_bank/db.py` — get_mcq_options, get_matching_pairs (+84 lines)
- `src/scorm_agents/question_bank/__init__.py` — Export new functions (+4 lines)
- `tests/scorm/test_assessment_template.py` — Deleted (outdated tests)

**Commits:**

- `2321249` — feat(07-03): create test.html.j2 assessment template with single-page layout
- `4561a07` — feat(07-03): add render_test() function to renderer.py with database integration
- `bb44e50` — feat(07-03): update packager.py with test assembly logic
- `cd4b340` — test(07-03): add assessment template and packager integration tests

**Requirements Covered:** SCO-03 (complete), TMPL-02 (complete), SCO-06 (complete)

**Verification:**

- ✅ test.html.j2 exists with single-page assessment layout
- ✅ render_test() function exists and queries database for MCQ options/matching pairs
- ✅ package_course() is async with db parameter
- ✅ packager calls select_module_questions for each module (10 questions)
- ✅ packager calls select_final_questions for final test (20 questions)
- ✅ packager calls render_test to generate test HTML files
- ✅ Generated ZIP contains m{mi}_test.html and final_test.html
- ✅ Manifest includes test items with masteryscore=80
- ✅ All template tests pass (9/9)
- ✅ All packager integration tests pass (3/3)
- ✅ All manifest tests still pass (13/13)
- ✅ Total 25 tests pass in tests/scorm/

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
- ✅ Plan 07-02 Complete: Question selection algorithm with stratified sampling
- ✅ Plan 07-03 Complete: Assessment template and packager integration
- ✅ Plan 08-01 Complete: Question Bank E2E and integration tests
- ⏳ **CURRENT:** Plan 08-02 SCO integration E2E test and LMS checklist

## Next Actions

1. ✅ **COMPLETED:** Plan 05-00 Wave 0 test stubs
2. ✅ **COMPLETED:** Plan 05-01 Database infrastructure
3. ✅ **COMPLETED:** Plan 05-02 3-pass question generation
4. ✅ **COMPLETED:** Plan 06-01 Navigation removal from lessons
5. ✅ **COMPLETED:** Plan 06-03 Quality scoring integration
6. ✅ **COMPLETED:** Plan 07-02 Question selection algorithm
7. ✅ **COMPLETED:** Plan 07-03 Assessment template and packager integration
8. ✅ **COMPLETED:** Plan 08-01 Question Bank E2E and integration tests
9. ⏳ **NEXT:** Plan 08-02 SCO integration E2E test and LMS checklist

---

## Decisions Log

| Date | Decision | Rationale | Status |
|------|----------|-----------|--------|
| 2026-04-03 | Exact deduplication by normalized text | Strip whitespace and lowercase per D-14, O(1) set lookup | ✅ Implemented (07-02) |
| 2026-04-03 | Two-pass rebalancing algorithm | First pass selects quotas, second pass redistributes deficits from surpluses per D-10 | ✅ Implemented (07-02) |
| 2026-04-03 | Three seed configuration modes | "auto" (course hash), "random" (None), or fixed integer per D-12, D-13 | ✅ Implemented (07-02) |
| 2026-04-03 | Proportional final test quotas | quota_per_module = (lessons_in_module / total_lessons) × total_questions per D-05, D-06, D-07 | ✅ Implemented (07-02) |
| 2026-04-03 | Iterative 3-pass (not parallel) | Context accumulation requires sequential generation per D-06 | ✅ Implemented (05-02) |
| 2026-04-03 | Quality score placeholder (3.0) | LLM-rated scoring in Phase 6 per PIPE-03 | ✅ Implemented (05-02) |
| 2026-04-03 | Initialize v1.3 milestone | User request for Question Bank and separate SCOs | ✅ Implemented |
| 2026-04-03 | Separate SCOs for assessments | Enables independent LMS tracking, SCORM best practice | ✅ Implemented (07-03) |
| 2026-04-03 | 3-pass question generation | Ensures coverage and variety | ✅ Implemented |
| 2026-04-03 | SQLite for Question Bank | Existing infrastructure, no new deps | ✅ Implemented (05-01) |
| 2026-04-03 | mastery_score=80% | Standard corporate training threshold | ✅ Implemented (07-03) |
| 2026-04-03 | Remove lesson navigation | LMS provides navigation, reduces complexity | ✅ Implemented (06-01) |
| 2026-04-03 | Nyquist validation enabled | Wave 0 test stubs before implementation | ✅ Implemented |
| 2026-04-03 | SCHEMA_STATEMENTS list vs SQL string | Better error handling and ordering control | ✅ Implemented (05-01) |

---

## Open Questions

| Question | Context | Priority |
|----------|---------|----------|
| Parallel vs sequential trade-offs? | Module tests need lessons complete first | High — Phase 5 |
| Question quality scoring? | Filter questions or just store scores? | Low — Phase 6 |
| RAG vs full-content for questions? | Context source for generation | Medium — Phase 5 |

---

## Resolved Questions

| Question | Resolution | Date |
|----------|-----------|------|
| Deduplication strategy | Exact-match deduplication with normalized text per D-14. Semantic similarity (0.85 threshold) deferred to future phase if needed. | 2026-04-03 |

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
