---
phase: 05-question-bank-infrastructure
slug: question-bank-infrastructure
status: draft
nyquist_compliant: true
wave_0_complete: false
created: 2026-04-03
---

# Phase 5 — Validation Strategy

> Per-phase validation contract for feedback sampling during execution.

---

## Test Infrastructure

| Property | Value |
|----------|-------|
| **Framework** | pytest 8.x + pytest-asyncio |
| **Config file** | pyproject.toml (existing) |
| **Quick run command** | `pytest tests/question_bank/ tests/pipeline/ -x --tb=short` |
| **Full suite command** | `pytest tests/ -v --tb=short` |
| **Estimated runtime** | ~60 seconds (unit), ~300 seconds (e2e with real LLM) |

---

## Sampling Rate

- **After every task commit:** Run `pytest tests/{feature}/ -x --tb=short`
- **After every plan wave:** Run `pytest tests/question_bank/ tests/pipeline/ -v --tb=short`
- **Before `/gsd-verify-work`:** Full suite must be green
- **Max feedback latency:** 30 seconds (unit tests)

---

## Per-Task Verification Map

| Task ID | Plan | Wave | Requirement | Test Type | Automated Command | File Exists | Status |
|---------|------|------|-------------|-----------|-------------------|-------------|--------|
| 05-00-01 | 00 | 0 | QBANK-01 | unit | `pytest tests/question_bank/test_schema.py -x` | ❌ W0 | ⬜ pending |
| 05-00-02 | 00 | 0 | QBANK-01 | unit | `pytest tests/question_bank/test_db.py -x` | ❌ W0 | ⬜ pending |
| 05-00-03 | 00 | 0 | QBANK-02 | unit | `pytest tests/question_bank/test_generation.py -x` | ❌ W0 | ⬜ pending |
| 05-00-04 | 00 | 0 | QBANK-03 | unit | `pytest tests/question_bank/test_storage.py -x` | ❌ W0 | ⬜ pending |
| 05-00-05 | 00 | 0 | PIPE-01 | unit | `pytest tests/pipeline/test_module_graph.py -x` | ❌ W0 | ⬜ pending |
| 05-00-06 | 00 | 0 | PIPE-02 | integration | `pytest tests/pipeline/test_pipeline_integration.py -x` | ❌ W0 | ⬜ pending |
| 05-00-07 | 00 | 0 | PIPE-02 | e2e | `pytest tests/e2e/test_question_pipeline.py -x` | ❌ W0 | ⬜ pending |
| 05-01-01 | 01 | 1 | QBANK-01 | unit | `pytest tests/question_bank/test_schema.py -x` | ❌ W0 | ⬜ pending |
| 05-01-02 | 01 | 1 | QBANK-01 | unit | `pytest tests/question_bank/test_db.py -x` | ❌ W0 | ⬜ pending |
| 05-01-03 | 01 | 1 | QBANK-01 | unit | `pytest tests/question_bank/ -x --tb=short` | ❌ W0 | ⬜ pending |
| 05-02-01 | 02 | 2 | QBANK-02 | unit | `pytest tests/question_bank/test_generation.py -x` | ❌ W0 | ⬜ pending |
| 05-02-02 | 02 | 2 | QBANK-03 | unit | `pytest tests/question_bank/test_storage.py -x` | ❌ W0 | ⬜ pending |
| 05-02-03 | 02 | 2 | QBANK-02, QBANK-03 | integration | `pytest tests/question_bank/ tests/e2e/test_question_pipeline.py -x` | ❌ W0 | ⬜ pending |
| 05-03-01 | 03 | 3 | PIPE-01 | unit | `pytest tests/pipeline/test_module_graph.py -x` | ❌ W0 | ⬜ pending |
| 05-03-02 | 03 | 3 | PIPE-01 | integration | `pytest tests/pipeline/test_pipeline_integration.py -x` | ❌ W0 | ⬜ pending |
| 05-03-03 | 03 | 3 | PIPE-02 | e2e | `pytest tests/e2e/test_question_pipeline.py -x` | ❌ W0 | ⬜ pending |

*Status: ⬜ pending · ✅ green · ❌ red · ⚠️ flaky*

### Sampling Compliance Per Wave

| Wave | Total Tasks | With Automated Verify | Coverage | Nyquist Rule |
|------|-------------|----------------------|----------|--------------|
| Wave 0 | 7 | 7 (stub tests) | 100% | ✅ ≥2/3 |
| Wave 1 | 3 | 3 (test execution) | 100% | ✅ ≥2/3 |
| Wave 2 | 3 | 3 (test execution) | 100% | ✅ ≥2/3 |
| Wave 3 | 3 | 3 (test execution) | 100% | ✅ ≥2/3 |

**Nyquist Rule:** ≥2/3 of tasks in each wave must have automated verification — SATISFIED (100% across all waves)

---

## Wave 0 Requirements

- [ ] `tests/question_bank/test_schema.py` — stubs for QBANK-01 (database schema validation)
- [ ] `tests/question_bank/test_db.py` — stubs for QBANK-01 (CRUD operations)
- [ ] `tests/question_bank/test_generation.py` — stubs for QBANK-02 (3-pass generation)
- [ ] `tests/question_bank/test_storage.py` — stubs for QBANK-03 (batch storage with metadata)
- [ ] `tests/pipeline/test_module_graph.py` — stubs for PIPE-01 (sub-graph sequential dependency)
- [ ] `tests/pipeline/test_pipeline_integration.py` — stubs for PIPE-01 (pipeline integration)
- [ ] `tests/e2e/test_question_pipeline.py` — stubs for PIPE-02 (end-to-end with real LLM)
- [ ] `tests/conftest.py` — question bank database fixture (WAL mode, temp file)

*Wave 0 creates stub test files with `pytest.mark.skip(reason="Wave N implementation needed")` — all tests will be skipped until implementation in Waves 1-3 populates them.*

---

## Manual-Only Verifications

| Behavior | Requirement | Why Manual | Test Instructions |
|----------|-------------|------------|-------------------|
| Real LLM question quality assessment | PIPE-02 | Requires human judgment of question appropriateness | 1. Run E2E test: `pytest tests/e2e/test_question_pipeline.py -v` 2. Review generated questions in question_bank.db 3. Verify 18-30 questions per lesson with natural variation 4. Check no exact duplicates |
| Database WAL mode verification | QBANK-01 | Requires checking SQLite PRAGMA settings | 1. `sqlite3 data/question_bank.db "PRAGMA journal_mode;"` 2. Should return "wal" |
| Module test generation timing | PIPE-01 | Requires log inspection for sequential timing | 1. Run pipeline with `SCORM_LOG_LEVEL=DEBUG` 2. Verify logs show "All lessons complete" before "Generating module test" |

*Automated tests cover correctness; manual verification covers observational behaviors.*

---

## Requirement → Test Coverage Matrix

| Requirement | Wave 0 Stubs | Wave 1 Tests | Wave 2 Tests | Wave 3 Tests | Coverage |
|-------------|--------------|--------------|--------------|--------------|----------|
| **QBANK-01** — SQLite schema with indexing | test_schema.py, test_db.py | 05-01-01, 05-01-02 | — | — | 100% |
| **QBANK-02** — 3-pass question generation | test_generation.py | — | 05-02-01 | — | 100% |
| **QBANK-03** — Question storage with metadata | test_storage.py | — | 05-02-02 | — | 100% |
| **PIPE-01** — Sequential module question generation | test_module_graph.py, test_pipeline_integration.py | — | — | 05-03-01, 05-03-02 | 100% |
| **PIPE-02** — Real tests only (no mocks) | test_question_pipeline.py (e2e) | — | — | 05-03-03 | 100% |

---

## Validation Sign-Off

- [x] All tasks have `<automated>` verify or Wave 0 dependencies
- [x] Sampling continuity: no 3 consecutive tasks without automated verify
- [x] Wave 0 covers all MISSING references in RESEARCH.md
- [x] No watch-mode flags
- [x] Feedback latency < 60s for unit tests
- [x] `nyquist_compliant: true` set in frontmatter

**Approval:** pending execution

---

## Test Commands Reference

### Quick Development Loop
```bash
# Run just question bank unit tests
pytest tests/question_bank/ -x --tb=short

# Run just pipeline unit tests  
pytest tests/pipeline/ -x --tb=short

# Run all Phase 5 related tests (excluding slow E2E)
pytest tests/question_bank/ tests/pipeline/ -x --tb=short
```

### Pre-Verification (Full Suite)
```bash
# All unit and integration tests
pytest tests/question_bank/ tests/pipeline/ -v --tb=short

# Include E2E (takes 5-10 minutes due to real LLM calls)
pytest tests/e2e/test_question_pipeline.py -v --tb=short
```

### Database Verification
```bash
# Verify schema created correctly
sqlite3 data/question_bank.db ".schema"

# Verify indexes exist
sqlite3 data/question_bank.db ".indexes"

# Verify WAL mode enabled
sqlite3 data/question_bank.db "PRAGMA journal_mode;"

# Check question count per lesson
sqlite3 data/question_bank.db "SELECT lesson_id, COUNT(*) FROM questions GROUP BY lesson_id;"
```

---

*Generated during revision phase — addresses Blocker 1 from Plan Checker verification.*
