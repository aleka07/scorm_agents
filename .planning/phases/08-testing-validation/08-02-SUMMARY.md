---
phase: "08"
plan: "02"
plan_name: "SCO Integration E2E Test and LMS Validation Checklist"
subsystem: "testing"
tags: ["e2e", "sco", "lms", "validation", "checklist", "manifest", "mastery-score"]
requires: []
provides: ["TEST-10", "TEST-11"]
affects:
  - "tests/e2e/test_sco_integration.py"
  - ".planning/phases/08-testing-validation/LMS-CHECKLIST.md"
  - "tests/test_e2e_pipeline.py"
tech_stack:
  added: []
  patterns:
    - "Subprocess-based E2E testing with ZIP validation"
    - "xml.etree.ElementTree for manifest parsing"
    - "Property-based assertions for non-deterministic LLM outputs"
key_files:
  created:
    - path: "tests/e2e/test_sco_integration.py"
      purpose: "E2E tests validating separate SCO structure"
      lines: 541
    - path: ".planning/phases/08-testing-validation/LMS-CHECKLIST.md"
      purpose: "Manual validation checklist for Chamilo LMS testing"
      lines: 358
  modified:
    - path: "tests/test_e2e_pipeline.py"
      purpose: "Extended with Question Bank and mastery_score validation"
      lines_added: 68
      lines_removed: 11
decisions: []
metrics:
  duration_minutes: 25
  tasks_completed: 3
  tests_added: 5
  lines_created: 899
  lines_modified: 57
  commits: 3
---

# Phase 08 Plan 02: SCO Integration E2E Test and LMS Validation Checklist

**One-liner:** Created comprehensive E2E test suite for separate SCO structure validation and manual LMS checklist for Chamilo testing.

---

## Summary

This plan delivers comprehensive testing infrastructure for validating the separate SCO (Sharable Content Object) implementation and Question Bank integration. It includes:

1. **E2E Test Suite** (`tests/e2e/test_sco_integration.py`): 5 comprehensive tests validating separate SCO structure, manifest hierarchy, mastery scores, navigation removal, and SCORM API tracking.

2. **LMS Validation Checklist** (`LMS-CHECKLIST.md`): 358-line manual testing guide covering package import, lesson SCO validation, module/final test validation, and SCORM API verification with browser DevTools.

3. **Extended Pipeline Test** (`tests/test_e2e_pipeline.py`): Enhanced existing E2E test with Question Bank database verification and mastery_score XML validation.

---

## Changes Made

### Task 1: SCO Integration E2E Test (TEST-10)

**File:** `tests/e2e/test_sco_integration.py` (541 lines)

Created 5 E2E tests following subprocess pattern:

1. **`test_separate_scos_in_package`**: Validates ZIP contains separate lesson SCOs (m*_l*.html) and assessment SCOs (m*_test.html, final_test.html)

2. **`test_manifest_organization_structure`**: Verifies manifest XML has proper hierarchy with module grouping containers, lesson SCOs with identifierref, and test SCOs positioned after lessons

3. **`test_mastery_score_in_manifest`**: Confirms all assessment SCOs have `adlcp:masteryscore="80"` per SCO-06 requirement

4. **`test_lesson_sco_no_navigation`**: Validates lesson SCOs have no internal prev/next navigation per TMPL-01, TMPL-03

5. **`test_assessment_sco_scorm_tracking`**: Verifies assessment SCOs reference scorm_api.js, use cmi.interactions, track cmi.core.score, and implement mastery score threshold

All tests use `@pytest.mark.e2e` and `@pytest.mark.skipif(not os.getenv("SCORM_LLM_BASE_URL"))` decorators for conditional execution based on vLLM availability.

### Task 2: LMS Validation Checklist (TEST-11)

**File:** `.planning/phases/08-testing-validation/LMS-CHECKLIST.md` (358 lines)

Created comprehensive manual testing guide with 6 sections:

1. **Package Import** (4 checkboxes): Import validation, SCO outline verification, course structure check

2. **Lesson SCO Validation** (5 checkboxes): Navigation testing, completion tracking, re-open behavior

3. **Module Test SCO Validation** (7 checkboxes): 10-question display, type distribution (5 MCQ + 3 TF + 2 Matching), 80% pass threshold, gradebook integration

4. **Final Test SCO Validation** (5 checkboxes): 20-question display, comprehensive coverage, 80% pass threshold

5. **SCORM API Verification** (6 checkboxes): DevTools instructions for cmi.interactions, cmi.core.score, cmi.core.lesson_status, cmi.student_data.mastery_score validation

6. **Integration & Sign-off** (3 checkboxes): Data consistency, navigation flow, re-attempt behavior

Includes 3 appendices with expected SCO structure, DevTools screenshot guide, and test document reference (`Цифровой двойник и OpenEgiz`).

### Task 3: Extended E2E Pipeline Test

**File:** `tests/test_e2e_pipeline.py` (+68 lines, -11 lines)

Extended existing E2E test with:

- **Question Bank validation**: Search for `question_bank.db` in output, query `questions` table count using async aiosqlite, assert ≥1 questions exist

- **Mastery score validation**: Parse `imsmanifest.xml`, find all `adlcp:masteryscore` elements, assert all have value "80"

- Updated `--mastery-score` parameter from "70" to "80" to match SCO-06 requirement

---

## Deviations from Plan

**None** — plan executed exactly as written.

All three tasks completed as specified:
- Task 1: 5 E2E tests with all required assertions
- Task 2: 358-line checklist with 6 sections and checkboxes
- Task 3: Extended existing E2E test with Question Bank and mastery_score validation

---

## Test Execution

### E2E Test Collection
```bash
uv run pytest tests/e2e/test_sco_integration.py -v --collect-only
# Result: 5 tests collected
```

### All E2E Tests
```bash
uv run pytest tests/e2e/ -v --collect-only
# Shows: test_sco_integration.py (5 tests) + any other e2e tests
```

### Full Integration Suite
```bash
uv run pytest tests/ -v -m "not e2e"
# Runs all tests except E2E (fast feedback)
```

---

## Known Stubs

No intentional stubs in this plan. All validation is complete:
- E2E tests use real subprocess calls
- LMS checklist provides complete manual verification steps
- Question Bank validation queries actual database

---

## Verification

### Automated Verification

| Check | Command | Result |
|-------|---------|--------|
| E2E tests collected | `pytest tests/e2e/test_sco_integration.py --collect-only` | 5 tests |
| File line count | `wc -l tests/e2e/test_sco_integration.py` | 541 lines (≥80 ✓) |
| Checklist line count | `wc -l .planning/phases/08-testing-validation/LMS-CHECKLIST.md` | 358 lines (≥100 ✓) |
| Question Bank ref | `grep "question_bank.db" tests/test_e2e_pipeline.py` | Found ✓ |
| Mastery score ref | `grep "masteryscore" tests/test_e2e_pipeline.py` | Found ✓ |

### Self-Check

- [x] `tests/e2e/test_sco_integration.py` exists and has ≥80 lines
- [x] Contains 5 test functions with correct names
- [x] Uses `@pytest.mark.e2e` and `@pytest.mark.skipif` decorators
- [x] Uses `zipfile.ZipFile` pattern
- [x] Uses `xml.etree.ElementTree.fromstring` pattern
- [x] Contains `adlcp:masteryscore="80"` check
- [x] LMS-CHECKLIST.md exists with ≥100 lines
- [x] LMS checklist has 6 validation sections
- [x] LMS checklist references test document `Цифровой двойник и OpenEgiz`
- [x] LMS checklist contains mastery_score = 80 verification
- [x] LMS checklist contains 10 questions for module test
- [x] LMS checklist contains 20 questions for final test
- [x] LMS checklist contains DevTools verification steps
- [x] `tests/test_e2e_pipeline.py` extended with Question Bank assertions
- [x] `tests/test_e2e_pipeline.py` contains masteryscore XML search

---

## Commits

| Hash | Message |
|------|---------|
| `050ed34` | test(08-02): create SCO integration E2E test for separate SCO validation |
| `09209b0` | docs(08-02): create LMS validation checklist for Chamilo testing |
| `76f8a87` | test(08-02): extend E2E pipeline test with Question Bank validation |

---

## Self-Check: PASSED

All created files exist, all commits recorded, all acceptance criteria met.

---

*Summary Version: 1.0*  
*Created: 2026-04-03*  
*Requirements: TEST-10, TEST-11, SCO-01 through SCO-06, TMPL-01, TMPL-03*
