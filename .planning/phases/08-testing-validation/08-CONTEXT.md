# Phase 8: Testing & Validation - Context

**Gathered:** 2026-04-03
**Status:** Ready for planning
**Language:** Discussion conducted in Russian per user preference

<domain>
## Phase Boundary

Comprehensive test coverage and LMS validation for the Question Bank and separate SCOs implementation. This phase validates that:
1. Question Bank generates and stores questions correctly (TEST-09)
2. Random selection produces valid test compositions (TEST-10)
3. Separate SCOs load and track correctly in Chamilo LMS (TEST-11)

**Requirements covered:** TEST-09, TEST-10, TEST-11

**Test Document:** `/home/gx10-5/projects/scorm_agents/input/Цифровой двойник и OpenEgiz.docx` — real corporate document for realistic E2E testing

</domain>

<decisions>
## Implementation Decisions

### Test Document Strategy

- **D-01:** Use existing real document: `/home/gx10-5/projects/scorm_agents/input/Цифровой двойник и OpenEgiz.docx`
  - Real corporate document for realistic testing
  - Sufficient content for Question Bank generation (18-30 questions per lesson)
  - Russian language (primary supported language)
  - No need to create synthetic fixtures

### LMS Validation Approach

- **D-02:** Manual checklist for Chamilo LMS validation (TEST-11)
  - Step-by-step testing guide for human tester
  - Covers: import, lesson display (no nav), assessment tracking, 80% mastery score
  - Not automated (no Chamilo API available)
  - Manual verification of SCORM API calls in browser

### Question Bank Verification Depth

- **D-03:** Full verification level for Question Bank (TEST-09)
  - Verify 3-pass generation produces 18-30 questions per lesson
  - Verify all metadata fields populated (lesson_id, module_id, question_type, difficulty, quality_score)
  - Verify exact deduplication works (no identical questions)
  - Verify stratified selection works (correct question type composition)
  - Database state assertions in tests

### Statistical Validation Approach

- **D-04:** Integration check (not statistical analysis) for random selection (TEST-10)
  - Run full pipeline and verify tests assemble without errors
  - Verify question type counts match requirements (5 MCQ + 3 TF + 2 Matching for module tests)
  - Verify no duplicates in selected test questions
  - Do NOT require statistical distribution analysis (100+ runs)
  - Accept occasional random variance in selection

### Test Scope Balance

- **D-05:** Balanced test approach
  - **E2E tests:** 1-2 tests using real document, real vLLM, full pipeline
  - **Integration tests:** 5-10 tests for Question Bank operations (selection, deduplication) with real SQLite but mocked LLM
  - **LMS checklist:** Manual validation steps for Chamilo
  - No standalone unit tests for simple algorithms

### Test Infrastructure

- **D-06:** Extend existing test patterns
  - Use `tests/e2e/` directory for E2E tests
  - Use `tests/question_bank/` for integration tests
  - Follow existing pytest-asyncio patterns
  - Reuse `question_bank_db` fixture from conftest.py

### No Mock Tests Policy

- **D-07:** Real tests only — no mocks for core functionality
  - E2E tests: real document, real vLLM calls
  - Integration tests: real SQLite database operations
  - Exception: Can mock LLM only for isolated algorithm tests (not E2E)

### the agent's Discretion

- Exact assertion thresholds for question counts (allow ±1 variance?)
- Specific error messages to verify
- Test timeout values for E2E tests
- LMS checklist format (markdown vs HTML)
- How to handle vLLM unavailability in CI environment

</decisions>

<canonical_refs>
## Canonical References

**Downstream agents MUST read these before planning or implementing.**

### Phase 8 Requirements
- `.planning/REQUIREMENTS.md` § TEST-09 — Question bank E2E tests
- `.planning/REQUIREMENTS.md` § TEST-10 — Random selection tests
- `.planning/REQUIREMENTS.md` § TEST-11 — Separate SCO LMS integration tests

### Prior Phase Context
- `.planning/phases/05-question-bank-infrastructure/05-CONTEXT.md` — Question Bank schema and generation
- `.planning/phases/06-sco-types-templates/06-CONTEXT.md` — SCO types and templates
- `.planning/phases/07-manifest-assessment-integration/07-CONTEXT.md` — Manifest structure and selection algorithm

### Testing Patterns
- `.planning/codebase/TESTING.md` — pytest patterns, fixtures, E2E test structure
- `tests/conftest.py` — Existing fixtures including `question_bank_db`
- `tests/test_e2e_pipeline.py` — E2E test pattern to extend

### Question Bank Implementation
- `src/scorm_agents/question_bank/db.py` — Database operations to test
- `src/scorm_agents/question_bank/schema.py` — Data models for assertions
- `src/scorm_agents/question_bank/selection.py` — Selection algorithm (from Phase 7)

### SCORM Implementation
- `src/scorm_agents/scorm/packager.py` — Packaging to test
- `src/scorm_agents/scorm/manifest.py` — Manifest generation
- `src/scorm_agents/scorm/templates/test.html.j2` — Assessment template

</canonical_refs>

<code_context>
## Existing Code Insights

### Reusable Assets

- **E2E test pattern** (`tests/test_e2e_pipeline.py`):
  - Subprocess-based full pipeline test
  - Health check validation
  - SCORM ZIP structure validation
  - Extend to verify Question Bank and SCO types

- **Question Bank fixtures** (`tests/conftest.py`):
  - `question_bank_db` — temporary SQLite database
  - `sample_lesson_content` — test content for generation
  - Ready for integration tests

- **Test infrastructure**:
  - `pytest.mark.e2e` — marker for E2E tests
  - `pytest.mark.asyncio` — async test support
  - `tests/question_bank/` — existing test directory

### Established Patterns

- **E2E tests:** Use subprocess to run full CLI pipeline, validate outputs
- **Integration tests:** Use real database, mock external APIs when needed
- **Fixtures:** Factory functions for test data, temporary directories
- **Assertions:** Focus on behavior, not implementation details

### Integration Points

- **E2E tests:** Call `scorm-agents create` with real document, verify Question Bank populated
- **Integration tests:** Import Question Bank modules directly, test selection/deduplication
- **LMS validation:** Manual testing guide referencing generated SCORM package

### Files to Create/Modify

1. `tests/e2e/test_question_bank_e2e.py` — NEW: E2E test with real document
2. `tests/question_bank/test_selection.py` — NEW: Selection algorithm tests
3. `tests/question_bank/test_deduplication.py` — NEW: Deduplication tests
4. `.planning/phases/08-testing-validation/LMS-CHECKLIST.md` — NEW: Manual validation steps
5. Update `tests/test_e2e_pipeline.py` — Extend to verify separate SCOs

</code_context>

<specifics>
## Specific Requirements

### Test Document

**Source:** `/home/gx10-5/projects/scorm_agents/input/Цифровой двойник и OpenEgiz.docx`

**Usage:**
- Copy/link to temporary directory for E2E test
- Russian language (primary target)
- Expected: 2-3 modules worth of content
- Should generate 18-30 questions per lesson via 3-pass generation

### E2E Test Scenarios (TEST-09)

**Test: Question Bank E2E**
```python
@pytest.mark.e2e
async def test_question_bank_e2e_with_real_document():
    """Real document → Question Bank populated with variations."""
    # Run pipeline with Цифровой двойник и OpenEgiz.docx
    # Verify Question Bank has questions
    # Verify 3-pass generation (18-30 per lesson)
    # Verify metadata populated
```

### Integration Test Scenarios (TEST-10)

**Test: Random Selection**
```python
async def test_selection_produces_valid_test_composition():
    """Selection produces correct question type counts."""
    # Mock Question Bank with known questions
    # Select 10 questions for module test
    # Assert: 5 MCQ, 3 True/False, 2 Matching
    # Assert: No duplicates
```

**Test: Deduplication**
```python
async def test_exact_deduplication_removes_duplicates():
    """Exact text match deduplication works."""
    # Add duplicate questions to bank
    # Select questions
    # Assert: No duplicates in result
```

### LMS Checklist (TEST-11)

**Chamilo LMS Validation Steps:**

1. **Import:**
   - Import SCORM package into Chamilo
   - Verify no import errors
   - Verify all SCOs appear in course outline

2. **Lesson SCOs:**
   - Open Lesson 1.1
   - Verify: No prev/next buttons in content
   - Verify: LMS navigation works (if available)
   - Complete lesson, verify status saved

3. **Module Test SCOs:**
   - Open Module 1 Test
   - Verify: 10 questions displayed
   - Verify: Question types (MCQ, TF, Matching)
   - Submit test, verify score calculation
   - Verify: Pass at 8/10, Fail below

4. **Final Test SCO:**
   - Open Final Test
   - Verify: 20 questions from all modules
   - Verify: Pass at 16/20

5. **SCORM Tracking:**
   - Open browser dev tools
   - Verify: cmi.interactions.n.* calls
   - Verify: cmi.core.lesson_status updates
   - Verify: cmi.core.score.raw/max populated

</specifics>

<deferred>
## Deferred Ideas

### Future Test Enhancements

- **Automated LMS testing:** If Chamilo API becomes available
- **Performance benchmarks:** Track question generation time, compare to 30% overhead limit
- **Visual regression tests:** Screenshot comparison of lesson/test templates
- **Cross-LMS testing:** Moodle, SCORM Cloud validation (if needed)

### Reviewed Todos (not folded)

None — no pending todos matched Phase 8 scope.

</deferred>

---

*Phase: 08-testing-validation*
*Context gathered: 2026-04-03*
*Discussion language: Russian (user preference)*
