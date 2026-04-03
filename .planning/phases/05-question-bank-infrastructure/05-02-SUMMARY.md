---
phase: 05-question-bank-infrastructure
plan: 02
wave: 2
subsystem: Question Bank Infrastructure
tags: [generation, storage, 3-pass, context-accumulation, qb-02, qb-03]
requirements:
  covered:
    - QBANK-02
    - QBANK-03
  partially: []
  pending: [QBANK-04, QBANK-05]
tech-stack:
  added:
    - 3-pass iterative generation with context accumulation
    - Batch storage with transaction support
  patterns:
    - Iterative generation (not parallel) per D-06
    - Context accumulation via previous_questions_text
    - Transactional batch storage (all-or-nothing)
    - Normalized schema (options/pairs in child tables)
    - UUID generation per question
key-files:
  created:
    - src/scorm_agents/assessment/generator.py (490 lines)
    - src/scorm_agents/question_bank/storage.py (318 lines)
    - src/scorm_agents/pipeline/states.py (62 lines)
  modified:
    - tests/conftest.py (+30 lines, sample_lesson_content fixture)
    - tests/question_bank/test_generation.py (12 tests enabled)
    - tests/question_bank/test_storage.py (10 tests enabled)
decisions:
  - "D-06 validated: Iterative 3-pass generation with context accumulation prevents duplicates"
  - "D-07 validated: Each pass generates ALL types: MCQ (3-5), True/False (2-3), Matching (1-2)"
  - "D-08 validated: No Bloom taxonomy stored — natural variation through iterative generation"
  - "QBANK-02 validated: 3-pass generation produces 18-30 questions per lesson"
  - "QBANK-03 validated: All metadata fields populated (lesson_id, module_id, difficulty, quality_score, generation_pass)"
metrics:
  duration: "~60 minutes"
  completed_date: "2026-04-03"
  tasks_completed: 3
  files_created: 3
  files_modified: 3
  tests_enabled: 22
  test_coverage: "100% of QBANK-02, QBANK-03"
  lines_of_code: 870 (new)
  commits: 4
---

# Phase 05 Plan 02: 3-Pass Question Generation & Storage Summary

**One-liner:** Implemented 3-pass iterative question generation with context accumulation and batch storage, delivering 18-30 questions per lesson with full QBANK-03 metadata — 22 tests passing.

## What Was Built

This Wave 2 plan implemented the core question generation and storage layer following the Nyquist principle (test stubs from Wave 0 → implementation → enabled tests in Wave 2).

### 3-Pass Iterative Generation (D-06, D-07)

**Architecture Pattern:** Iterative (not parallel) with context accumulation

```
Pass 1: Generate questions (no context)
  ↓
Pass 2: Generate questions with "Previously generated: ..." context
  ↓
Pass 3: Generate questions with "Previously generated: ..." (passes 1+2) context
  ↓
Deduplicate exact matches → Final set (18-30 questions)
```

**Target Distribution Per Lesson:**
| Type | Per Pass | Total (3 passes) |
|------|----------|------------------|
| MCQ | 3-5 | 9-15 |
| True/False | 2-3 | 6-9 |
| Matching | 1-2 | 3-6 |
| **Total** | **6-10** | **18-30** |

**Key Implementation Details:**
- `generate_lesson_questions_3pass()` in `assessment/generator.py`
- Context block includes truncated question text (100 chars max) from previous passes
- `generation_pass` field set to 1, 2, or 3 per question
- Exact deduplication via `_deduplicate_exact()` (normalized lowercase comparison)
- Retry logic with exponential backoff via `@retry_async`

### Batch Storage with Metadata (QBANK-03)

**Storage Architecture:**

```
save_questions_batch()
├── BEGIN TRANSACTION
├── For each question:
│   ├── Generate UUID if needed
│   ├── Set created_at to ISO8601 UTC
│   ├── Insert into questions table (all 12 fields)
│   ├── If MCQ: Insert options into mcq_options table
│   └── If Matching: Insert pairs into matching_pairs table
└── COMMIT (or ROLLBACK on error)
```

**Metadata Fields (All Populated):**
- `question_id`: UUID v4
- `lesson_id`, `module_id`, `course_id`: Hierarchical identifiers
- `question_type`: 'mcq', 'true_false', or 'matching'
- `difficulty`: 'easy', 'medium', or 'hard' (default: medium)
- `quality_score`: 3.0 (placeholder for Phase 6 LLM rating per PIPE-03)
- `created_at`: ISO8601 timestamp
- `used_in_tests`: 0 (incremented when selected for tests)
- `generation_pass`: 1, 2, or 3

**Correct Answer Serialization:**
- MCQ: `option_id` of the correct option
- True/False: `"true"` or `"false"`
- Matching: JSON array of pair objects `[{"left": "...", "right": "..."}, ...]`

### Pipeline State Extensions

Added `src/scorm_agents/pipeline/states.py` with:
- `PipelineState`: Extended with `question_bank_ids` and `generation_passes_complete`
- `LessonState`: Added `lesson_id`, `module_id`, `course_id`, `generation_pass`, `previous_questions_text`
- `QuestionBankState`: For tracking question bank operations in pipeline

## Test Results

```
$ uv run pytest tests/question_bank/test_generation.py tests/question_bank/test_storage.py -v
============================= 22 passed in 4.75s ==============================

Tests by file:
- test_generation.py: 12 passed (3-pass generation, context accumulation, deduplication)
- test_storage.py: 10 passed (batch storage, metadata, transaction atomicity)
```

### Generation Tests (12)

| Test | What It Verifies |
|------|------------------|
| `test_generate_lesson_questions_3pass_returns_18_to_30_questions` | Total count 18-30 |
| `test_generation_pass_field_set_correctly` | generation_pass is 1, 2, or 3 |
| `test_pass_1_generates_without_context` | Pass 1 has no "Previously generated" block |
| `test_pass_2_includes_pass_1_context` | Pass 2 prompt includes pass 1 excerpts |
| `test_pass_3_includes_passes_1_and_2_context` | Pass 3 prompt includes passes 1+2 |
| `test_mcq_count_9_to_15_total` | MCQ count in target range |
| `test_true_false_count_6_to_9_total` | True/False count in target range |
| `test_matching_count_3_to_6_total` | Matching count in target range |
| `test_no_exact_duplicate_questions` | Exact text deduplication works |
| `test_invalid_json_response_handling` | LLMError raised on bad JSON |
| `test_build_context_block_empty` | Empty context returns "" |
| `test_build_context_block_with_questions` | Context block formatted correctly |

### Storage Tests (10)

| Test | What It Verifies |
|------|------------------|
| `test_save_questions_batch_stores_all_questions` | Batch stores all 18-30 questions |
| `test_question_uuid_generation` | UUID v4 generated if missing |
| `test_mcq_options_stored_in_separate_table` | Options in mcq_options table |
| `test_matching_pairs_stored_in_separate_table` | Pairs in matching_pairs table |
| `test_all_metadata_fields_populated` | All 12 QBANK-03 fields set |
| `test_correct_answer_serialized_per_type` | Type-specific serialization |
| `test_batch_transaction_atomicity` | All-or-nothing on error |
| `test_created_at_iso8601_format` | Valid ISO8601 timestamp |
| `test_quality_score_placeholder` | quality_score = 3.0 default |
| `test_serialize_correct_answer` | Serialization helper works |

## Files Created/Modified

### Created (3 files, 870 lines)

1. `src/scorm_agents/assessment/generator.py` — 3-pass iterative generator (490 lines)
2. `src/scorm_agents/question_bank/storage.py` — Batch storage with metadata (318 lines)
3. `src/scorm_agents/pipeline/states.py` — Extended pipeline states (62 lines)

### Modified (3 files)

1. `tests/conftest.py` — Added `sample_lesson_content` fixture (+30 lines)
2. `tests/question_bank/test_generation.py` — 12 tests enabled (was stubs)
3. `tests/question_bank/test_storage.py` — 10 tests enabled (was stubs)

## Deviations from Plan

None — plan executed exactly as written.

### Implementation Notes

1. **Context accumulation format:** Truncates to 100 chars with "..." suffix if longer. Full context block includes "Previously generated questions (DO NOT duplicate these):" header.

2. **Deduplication scope:** Exact text match only (normalized lowercase). Semantic deduplication (0.85 similarity threshold) deferred to Phase 7 per RESEARCH.md.

3. **Transaction handling:** Uses `BEGIN TRANSACTION` / `COMMIT` / `ROLLBACK` pattern. On any exception, full rollback ensures database consistency.

4. **Pydantic dataclass validation:** Question type and generation_pass validated at instantiation time via `@pydantic.dataclasses.dataclass`.

## Auth Gates

None. No authentication required for question generation and storage.

## Known Stubs

No intentional stubs — all functionality implemented and tested.

**Pending (Phase 6, 7):**
- Quality scoring (PIPE-03) — currently 3.0 placeholder
- Semantic deduplication (QBANK-05) — deferred to Phase 7
- Random question selection (QBANK-04) — Phase 7

## Self-Check: PASSED

All verification passed:
- ✅ 22 tests pass (pytest returns 0 failures)
- ✅ 3-pass generator produces 18-30 questions (simulated with mocks)
- ✅ Context accumulation verified in prompt tests
- ✅ All QBANK-03 metadata fields populated
- ✅ MCQ options and matching pairs stored in normalized tables
- ✅ Transaction atomicity verified
- ✅ No exact duplicates after deduplication
- ✅ ISO8601 timestamp format validated
- ✅ UUID generation working

## Commits

| Hash | Message |
|------|---------|
| b123441 | feat(05-02): implement 3-pass iterative question generation with context accumulation |
| 5eaadae | feat(05-02): implement batch question storage with metadata per QBANK-03 |
| 632c759 | feat(05-02): add extended pipeline states with generation tracking |
| ec36bb2 | test(05-02): enable and implement 22 question bank tests |

## Next Steps

Ready for Wave 3 implementation (05-03-PLAN.md):
1. Pipeline integration — wire 3-pass generation into lesson processing
2. Module test generation — sequential pipeline after lessons complete
3. E2E testing — real LLM integration per PIPE-02

---
*State tracking for GSD workflow*
*Last updated: 2026-04-03*
