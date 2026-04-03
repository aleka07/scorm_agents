---
phase: 05-question-bank-infrastructure
plan: 00
wave: 0
subsystem: Testing Infrastructure
tags: [testing, stubs, wave-0, qb-01, qb-02, qb-03, pipe-01, pipe-02]
requirements:
  covered:
    - QBANK-01
    - QBANK-02
    - QBANK-03
    - PIPE-01
    - PIPE-02
tech-stack:
  patterns:
    - pytest stub pattern with @pytest.mark.skip
    - Nyquist validation from Day 1
key-files:
  created:
    - tests/question_bank/__init__.py
    - tests/question_bank/test_schema.py (90 lines)
    - tests/question_bank/test_db.py (115 lines)
    - tests/question_bank/test_generation.py (125 lines)
    - tests/question_bank/test_storage.py (114 lines)
    - tests/pipeline/__init__.py
    - tests/pipeline/test_module_graph.py (73 lines)
    - tests/pipeline/test_pipeline_integration.py (77 lines)
    - tests/e2e/__init__.py
    - tests/e2e/test_question_pipeline.py (82 lines)
  modified:
    - tests/conftest.py (+54 lines for question bank fixtures)
decisions:
  - "Nyquist validation enabled: All test stubs created before implementation"
  - "Wave 0 test stubs establish acceptance criteria for Waves 1-3"
  - "E2E tests marked with @pytest.mark.e2e and @pytest.mark.slow for selective running"
metrics:
  duration: "~15 minutes"
  completed_date: "2026-04-03"
  tasks_completed: 3
  files_created: 11
  test_stubs: 51
  commits: 3
---

# Phase 05 Plan 00: Wave 0 Test Stubs Summary

**One-liner:** Created 51 test stubs across 11 files establishing the Nyquist validation scaffolding for Question Bank Infrastructure.

## What Was Built

This Wave 0 plan established the testing infrastructure that subsequent waves will fill with actual implementations. Following the Nyquist principle, all tests were defined upfront to serve as acceptance criteria for the implementation work.

### Test Stub Coverage

| Category | File | Tests | Coverage |
|----------|------|-------|----------|
| Schema | test_schema.py | 7 | Question, MCQOption, MatchingPair dataclasses |
| Database | test_db.py | 9 | DB operations, migrations, WAL mode, cascade delete |
| Generation | test_generation.py | 10 | 3-pass generation, deduplication, counts |
| Storage | test_storage.py | 9 | Batch storage, UUIDs, transactions, metadata |
| Module Graph | test_module_graph.py | 6 | StateGraph structure, edges, fan-in |
| Pipeline Integration | test_pipeline_integration.py | 6 | Sub-graph execution, deadlock prevention |
| E2E Pipeline | test_question_pipeline.py | 4 | Real LLM end-to-end with timing |
| **Total** | **8 files** | **51** | **All QBANK-01/02/03, PIPE-01/02** |

### Files Created/Modified

1. `tests/question_bank/__init__.py` — Package marker
2. `tests/question_bank/test_schema.py` — Schema validation stubs (QBANK-01)
3. `tests/question_bank/test_db.py` — Database operation stubs (QBANK-01)
4. `tests/question_bank/test_generation.py` — 3-pass generation stubs (QBANK-02)
5. `tests/question_bank/test_storage.py` — Batch storage stubs (QBANK-03)
6. `tests/pipeline/__init__.py` — Package marker
7. `tests/pipeline/test_module_graph.py` — Sub-graph stubs (PIPE-01)
8. `tests/pipeline/test_pipeline_integration.py` — Integration stubs (PIPE-01)
9. `tests/e2e/__init__.py` — Package marker
10. `tests/e2e/test_question_pipeline.py` — E2E test stubs (PIPE-02)
11. `tests/conftest.py` — Extended with question bank fixtures

### Fixtures Added to conftest.py

- `question_bank_db` — Temporary database with WAL mode
- `sample_lesson_content` — Sample content for generation tests
- `simple_course_structure` — 1 module, 2 lessons
- `multi_module_course` — 2 modules, 2 lessons each

## Deviations from Plan

None — plan executed exactly as written. All 11 files created with proper pytest structure, all 51 tests marked with `@pytest.mark.skip` referencing the correct implementation waves (01, 02, 03).

## Verification Results

```bash
$ uv run pytest --collect-only tests/question_bank/ tests/pipeline/ tests/e2e/
========================= 51 tests collected in 0.02s ==========================

$ uv run pytest tests/question_bank/ tests/pipeline/ tests/e2e/
======================= 51 skipped, 4 warnings in 0.02s ========================
```

All tests:
- ✅ Discoverable by pytest
- ✅ Properly skipped (100% skip rate)
- ✅ Meet minimum line count requirements (all ≥50, e2e ≥40)
- ✅ Reference correct implementation waves
- ✅ Cover all required requirements (QBANK-01, 02, 03, PIPE-01, 02)

## Implementation Wave Mapping

| Test File | Wave | Task | Will Implement |
|-----------|------|------|----------------|
| test_schema.py | Wave 1 | 05-01-01 | Question dataclasses |
| test_db.py | Wave 1 | 05-01-02 | Database CRUD operations |
| test_generation.py | Wave 2 | 05-02-01 | 3-pass generation logic |
| test_storage.py | Wave 2 | 05-02-02 | Batch storage with metadata |
| test_module_graph.py | Wave 3 | 05-03-01 | LangGraph sub-graph |
| test_pipeline_integration.py | Wave 3 | 05-03-02 | Pipeline integration |
| test_question_pipeline.py | Wave 3 | 05-03-03 | E2E with real LLM |

## Auth Gates

None. No authentication required for test stub creation.

## Known Stubs

These stubs are intentional and will be filled in subsequent waves:

| File | Line | Stub | Resolution Wave |
|------|------|------|-----------------|
| conftest.py:246-254 | question_bank_db fixture | Implementation in 05-01-03 |
| conftest.py:257-262 | sample_lesson_content fixture | Implementation in 05-02-03 |
| conftest.py:265-271 | simple_course_structure fixture | Implementation in 05-03-03 |
| conftest.py:274-280 | multi_module_course fixture | Implementation in 05-03-03 |
| All test functions | pass | Implementation in respective waves |

## Self-Check: PASSED

All 11 files exist and are committed:
- ✅ tests/question_bank/__init__.py (3d4c8f9)
- ✅ tests/question_bank/test_schema.py (3d4c8f9)
- ✅ tests/question_bank/test_db.py (3d4c8f9)
- ✅ tests/question_bank/test_generation.py (eb78e7f)
- ✅ tests/question_bank/test_storage.py (eb78e7f)
- ✅ tests/pipeline/__init__.py (b1335c6)
- ✅ tests/pipeline/test_module_graph.py (b1335c6)
- ✅ tests/pipeline/test_pipeline_integration.py (b1335c6)
- ✅ tests/e2e/__init__.py (b1335c6)
- ✅ tests/e2e/test_question_pipeline.py (b1335c6)
- ✅ tests/conftest.py extended (b1335c6)

## Commits

| Hash | Message |
|------|---------|
| 3d4c8f9 | test(05-00): create question bank test stubs for schema and database |
| eb78e7f | test(05-00): create generation and storage test stubs |
| b1335c6 | test(05-00): create pipeline, e2e test stubs and conftest fixtures |

## Next Steps

Ready for Wave 1 implementation (05-01-PLAN.md):
1. Create Question dataclasses in src/scorm_agents/question_bank/schema.py
2. Implement database operations in src/scorm_agents/question_bank/db.py
3. Enable test_schema.py and test_db.py tests to pass
