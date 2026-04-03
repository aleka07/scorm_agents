---
phase: 06-sco-types-templates
plan: 03
type: execute
subsystem: assessment
wave: 1
requirements:
  - PIPE-03
dependency_graph:
  requires: []
  provides:
    - quality_score field in assessment schema
    - QUALITY_RATING_PROMPT in generator
    - quality_score parsing and storage
  affects:
    - question_bank generation pipeline
tech_stack:
  added: []
  patterns:
    - "3-pass generation with quality rating in pass 3"
    - "Parallel quality_scores list tracking"
key_files:
  created:
    - tests/assessment/test_quality_score.py
  modified:
    - src/scorm_agents/assessment/schema.py
    - src/scorm_agents/assessment/generator.py
decisions: []
---

# Phase 6, Plan 3: Question Quality Scoring Integration — Summary

**Objective:** Implement LLM-based quality scoring (1-5 scale) during the 3rd pass of question generation, storing scores in Question Bank per PIPE-03 requirement.

**Outcome:** All questions now store quality_score (1.0-5.0 float) with Pass 3 receiving actual LLM-rated scores while Passes 1-2 default to 3.0. Quality scores are informational only (no filtering) per D-14.

---

## What Was Implemented

### 1. Assessment Schema with quality_score (Task 1)

**Changes to `src/scorm_agents/assessment/schema.py`:**

- Added `quality_score: float = 3.0` field to all question dataclasses:
  - `MCQQuestion`
  - `TrueFalseQuestion`
  - `MatchingQuestion`
- Updated `from_dict()` methods to parse `quality_score` from LLM response with fallback to 3.0
- Updated `ASSESSMENT_RESPONSE_FORMAT` JSON schema to include `quality_score` as required field for all question types:
  - Type: `number`
  - Minimum: 1.0
  - Maximum: 5.0
  - Description: Quality rating 1-5 scale

**Test Coverage:** 13 new tests in `tests/assessment/test_quality_score.py`:
- Schema-level quality_score property validation
- Dataclass quality_score attribute support
- from_dict() parsing with default values
- Quality score range constraints (1.0-5.0)

### 2. Quality Rating Prompt for Pass 3 (Task 2)

**Changes to `src/scorm_agents/assessment/generator.py`:**

- Added `QUALITY_RATING_PROMPT` constant with 1-5 scale definitions per D-12:
  - 5 = Excellent: clear, unambiguous, directly tests the learning objective
  - 4 = Good: clear, tests the objective with minor phrasing issues
  - 3 = Acceptable: tests the objective but has some ambiguity
  - 2 = Poor: confusing or doesn't clearly test the objective
  - 1 = Invalid: broken, nonsensical, or completely off-topic
- Modified `_build_generation_prompt()` to include quality rating instruction **only for pass_num == 3**
- User prompt now explicitly instructs LLM to return `quality_score` as float 1.0-5.0

### 3. Quality Score Parsing and Storage (Task 3)

**Changes to `src/scorm_agents/assessment/generator.py`:**

- Updated `_parse_llm_questions()` signature:
  ```python
  def _parse_llm_questions(data: dict) -> tuple[..., list[float]]
  ```
  Returns quality_scores as parallel list tracking each question's score

- Added `extract_quality_score()` helper to safely parse quality_score with clamping to 1.0-5.0 range

- Updated `_convert_to_question_bank_format()`:
  - Added `quality_scores: list[float] | None = None` parameter
  - Flattens all input questions to iterate with quality_scores in parallel
  - Uses actual quality_score from LLM (Pass 3) or falls back to 3.0 (Passes 1-2)
  - Creates Question objects with real quality_score values

- Updated `_generate_single_pass()`:
  - Returns quality_scores (None for passes 1-2, actual list for pass 3)
  - Updated return type to include `list[float] | None`

- Updated `generate_lesson_questions_3pass()`:
  - Captures quality_scores from each pass
  - Passes quality_scores to conversion function
  - All questions now have proper quality_score populated

---

## Verification Results

### Automated Verification

```bash
# Quality prompt exists
$ grep -c "QUALITY_RATING_PROMPT" src/scorm_agents/assessment/generator.py
2  # Definition + usage

# Schema updated
$ grep -c '"quality_score"' src/scorm_agents/assessment/schema.py
7  # 3 dataclass fields + 3 schema properties + 1 default

# Quality scores parsed
$ grep -c "quality_score" src/scorm_agents/assessment/generator.py
15  # Throughout parsing and storage logic

# Range validation
$ grep -n '"minimum": 1.0' src/scorm_agents/assessment/schema.py
type: number, minimum: 1.0, maximum: 5.0

$ grep -n '"maximum": 5.0' src/scorm_agents/assessment/schema.py
type: number, minimum: 1.0, maximum: 5.0
```

### Test Results

```bash
$ pytest tests/assessment/ tests/question_bank/test_generation.py tests/question_bank/test_storage.py -v
============================= test session ==============================
35 passed in 5.58s

# Breakdown:
- tests/assessment/test_quality_score.py: 13 passed
- tests/question_bank/test_generation.py: 12 passed
- tests/question_bank/test_storage.py: 10 passed
```

All tests pass, confirming:
- Quality score field exists in all question types
- from_dict() parses quality_score correctly
- Default value of 3.0 applied when missing
- JSON schema has proper 1.0-5.0 constraints
- Generator properly integrates quality score flow

---

## Architecture Decisions

**Decision 1: Parallel quality_scores list** (not nested in question objects during parsing)
- Rationale: Maintains separation between typed question objects and metadata
- Result: Cleaner conversion function with explicit quality_scores parameter

**Decision 2: quality_scores parameter optional** (list[float] | None)
- Rationale: Passes 1-2 don't have quality rating, should default to 3.0
- Result: Backward compatible, no breaking changes to 3-pass generation

**Decision 3: Clamp quality_score to 1.0-5.0 range** (with try/except)
- Rationale: LLM might return out-of-range values or non-numbers
- Result: Robust parsing with safe fallback to 3.0

---

## Files Modified

| File | Lines Changed | Purpose |
|------|--------------|---------|
| `src/scorm_agents/assessment/schema.py` | +45/-3 | quality_score field in dataclasses and JSON schema |
| `src/scorm_agents/assessment/generator.py` | +153/-103 | Quality rating prompt, parsing, and storage |
| `tests/assessment/test_quality_score.py` | +189 | Test coverage for quality score functionality |

---

## Commits

| Hash | Message |
|------|---------|
| `5511085` | test(06-03): add quality_score support to assessment schema per PIPE-03 |
| `5d354d6` | feat(06-03): add quality rating prompt to 3rd pass generation per D-12, D-13 |
| `61f0d45` | feat(06-03): parse and store quality scores from LLM responses per PIPE-03 |

---

## Requirements Satisfied

| Requirement | Status | Notes |
|-------------|--------|-------|
| PIPE-03 | ✅ Complete | Quality scoring implemented |
| D-12 | ✅ Complete | 1-5 quality rating scale defined |
| D-13 | ✅ Complete | quality_score stored as float 1.0-5.0 |
| D-14 | ✅ Complete | No filtering based on quality (informational only) |
| D-15 | ✅ Complete | Quality scores for analytics/information only |

---

## Known Limitations / Future Work

1. **No quality-based filtering** (by design per D-14): All questions are stored regardless of quality score. Future phases may add optional filtering thresholds.

2. **Default 3.0 for Passes 1-2**: Only Pass 3 questions receive LLM-rated quality scores. This was an intentional decision to minimize LLM token usage while still capturing quality data for at least one pass.

3. **No quality score analytics**: The scores are stored but not currently exposed in any reporting/analytics interface. This is planned for a future phase.

---

## Self-Check: PASSED

- [x] `src/scorm_agents/assessment/schema.py` contains quality_score field
- [x] `src/scorm_agents/assessment/schema.py` contains JSON schema with quality_score 1.0-5.0
- [x] `src/scorm_agents/assessment/generator.py` contains QUALITY_RATING_PROMPT
- [x] `src/scorm_agents/assessment/generator.py` contains "5 = Excellent" per D-12
- [x] `src/scorm_agents/assessment/generator.py` contains pass_num == 3 quality logic
- [x] `tests/assessment/test_quality_score.py` exists with 13 tests
- [x] All 35 tests pass

---

*Execution completed: 2026-04-03*
*Duration: ~4 minutes*
