---
phase: 07-manifest-assessment-integration
plan: 02
type: execute
subsystem: database
tags: [stratified-sampling, deduplication, random-seed, question-bank, sqlite]

# Dependency graph
requires:
  - phase: 05-question-bank-infrastructure
    provides: [Question dataclass, database schema, CRUD operations]
  - phase: 06-03-quality-scoring
    provides: [quality_score field in Question, generation_pass tracking]
provides:
  - stratified_select() for type-based question distribution
  - deduplicate_exact() for exact-match deduplication
  - get_seed() for configurable reproducibility
  - calculate_final_test_quotas() for proportional distribution
  - select_module_questions() for module test generation
  - select_final_questions() for final test generation
affects: [assessment-generation, scorm-packaging, test-rendering]

# Tech tracking
tech-stack:
  added: []
  patterns: [stratified-random-sampling, exact-deduplication, proportional-allocation]

key-files:
  created:
    - src/scorm_agents/question_bank/selection.py
    - tests/question_bank/test_selection.py
  modified:
    - src/scorm_agents/question_bank/__init__.py

key-decisions:
  - "Exact deduplication uses normalized text (strip + lowercase) per D-14"
  - "Stratified selection includes rebalancing when types are insufficient per D-10"
  - "Seed configuration supports 'auto' (course hash), 'random', or fixed integer per D-12"
  - "Final test quotas use proportional distribution by lesson count with remainder handling per D-05"
  - "Deduplication applied before returning selected questions per QBANK-05"

patterns-established:
  - "Selection functions: pure functions with optional seed for reproducibility"
  - "Async convenience wrappers: select_module_questions/select_final_questions for database integration"
  - "Type-based distribution: MODULE_TEST_COMPOSITION and FINAL_TEST_COMPOSITION constants"
  - "Deficit tracking: first pass selects, second pass rebalances from surpluses"

requirements-completed: [QBANK-04, QBANK-05]

# Metrics
duration: 25min
completed: 2026-04-03
---

# Plan 07-02: Question Selection Algorithm Summary

**Stratified random sampling with exact-match deduplication, configurable seeds, and proportional final test quotas for Question Bank test generation (QBANK-04, QBANK-05)**

## Performance

- **Duration:** 25 min
- **Started:** 2026-04-03T14:30:00Z
- **Completed:** 2026-04-03T14:55:00Z
- **Tasks:** 3
- **Files modified:** 3
- **Tests added:** 31

## Accomplishments

- Implemented stratified selection algorithm with type-based distribution and automatic rebalancing
- Added exact-match deduplication using normalized question text per D-14
- Created configurable seed management supporting "auto" (course hash), "random", and fixed integers
- Built proportional quota calculation for final tests with remainder distribution
- Provided async convenience functions for module and final test question selection
- Delivered comprehensive 31-test suite covering composition, rebalancing, reproducibility, and integration

## Task Commits

Each task was committed atomically:

1. **Task 1: Create selection.py module** - `244a602` (feat)
2. **Task 2: Create comprehensive tests** - `439ce70` (test)
3. **Task 3: Add exports to package** - `0c1d33a` (feat)

**Plan metadata:** To be committed as final docs commit

## Files Created/Modified

- `src/scorm_agents/question_bank/selection.py` (497 lines) - Stratified sampling, deduplication, seed management, quota calculation
- `tests/question_bank/test_selection.py` (614 lines) - 31 unit tests covering all selection algorithms
- `src/scorm_agents/question_bank/__init__.py` - Added 6 selection function exports

## Decisions Made

1. **Exact deduplication before return:** Applied deduplicate_exact() at end of stratified_select() per QBANK-05
2. **Normalization strategy:** Strip whitespace and lowercase for exact matching per D-14
3. **Rebalancing algorithm:** Two-pass approach - first pass selects quotas, second pass redistributes deficits from surpluses
4. **Seed configuration:** Three modes: "auto" (SHA256 hash of course_id), "random" (None), or integer string
5. **Quota remainder handling:** Distribute to modules with largest fractional parts for fairness per D-05

## Deviations from Plan

### Auto-fixed Issues

**1. [Rule 1 - Bug] Fixed syntax error in type hints**
- **Found during:** Task 1 (selection.py creation)
- **Issue:** Used `list["Question")` instead of `list["Question"]` on line 59
- **Fix:** Corrected closing bracket from `)` to `]`
- **Files modified:** `src/scorm_agents/question_bank/selection.py`
- **Verification:** Import test passed after fix
- **Committed in:** Included in first commit (resolved before commit)

---

**Total deviations:** 1 auto-fixed (1 bug fix)
**Impact on plan:** Minor syntax correction. No architectural changes.

## Issues Encountered

1. **Syntax error in type hints:** Initially wrote `list["Question")` with mismatched brackets. Caught during import verification and corrected before commit.

## User Setup Required

None - no external service configuration required.

## Next Phase Readiness

- Question selection algorithms ready for integration with assessment generation pipeline
- Stratified selection can be called by module test generator for 10-question sets
- Final test selection ready for 20-question comprehensive assessment
- Deduplication ensures no duplicate questions appear in same test per QBANK-05
- Seed management enables reproducible test generation for course consistency

---
*Phase: 07-manifest-assessment-integration*
*Completed: 2026-04-03*
