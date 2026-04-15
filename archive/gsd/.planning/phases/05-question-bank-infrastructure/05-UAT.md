---
status: testing
phase: 05-question-bank-infrastructure
source:
  - 05-00-SUMMARY.md
  - 05-01-SUMMARY.md
  - 05-02-SUMMARY.md
  - 05-03-SUMMARY.md
started: 2026-04-03T14:00:00Z
updated: 2026-04-03T14:00:00Z
---

## Current Test

number: 1
name: Cold Start Smoke Test
expected: |
  Kill any running services. Run `uv run pytest --collect-only tests/question_bank/ tests/pipeline/` — pytest should discover all tests (51+) without errors. No import failures, no missing dependencies.
awaiting: user response

## Tests

### 1. Cold Start Smoke Test
expected: pytest discovers all question bank and pipeline tests without import errors
result: [pending]

### 2. Question Bank Schema Tests
expected: Run `uv run pytest tests/question_bank/test_schema.py -v` — all 7 tests pass (validation, serialization, enum constraints)
result: [pending]

### 3. Question Bank Database Tests
expected: Run `uv run pytest tests/question_bank/test_db.py -v` — all 9 tests pass (init, WAL mode, migrations, CRUD, cascade delete)
result: [pending]

### 4. 3-Pass Generation Tests
expected: Run `uv run pytest tests/question_bank/test_generation.py -v` — all 12 tests pass (3-pass generation, context accumulation, deduplication)
result: [pending]

### 5. Batch Storage Tests
expected: Run `uv run pytest tests/question_bank/test_storage.py -v` — all 10 tests pass (batch storage, metadata, transaction atomicity)
result: [pending]

### 6. Pipeline Module Graph Tests
expected: Run `uv run pytest tests/pipeline/test_module_graph.py -v` — all 6 tests pass (ModuleState structure, graph compilation, Send API, sequential edges)
result: [pending]

### 7. Pipeline Integration Tests
expected: Run `uv run pytest tests/pipeline/test_pipeline_integration.py -v` — all 6 tests pass (state transformation, multi-module courses, deadlock prevention)
result: [pending]

### 8. Database Schema Verification
expected: Run `sqlite3 data/question_bank.db ".schema"` — shows 4 tables (questions, mcq_options, matching_pairs, schema_version) with proper foreign keys
result: [pending]

### 9. Index Verification
expected: Run `sqlite3 data/question_bank.db ".indexes"` — shows 7 indexes (exceeds required 6)
result: [pending]

### 10. WAL Mode Verification
expected: Run `sqlite3 data/question_bank.db "PRAGMA journal_mode"` — returns "wal"
result: [pending]

### 11. CLI Health Check
expected: Run `uv run scorm-agents health` — shows connectivity status for LLM, embeddings, and reranker services
result: [pending]

### 12. E2E Test Structure
expected: Run `uv run pytest tests/e2e/test_question_pipeline.py --collect-only` — shows 4 E2E tests for real LLM integration
result: [pending]

## Summary

total: 12
passed: 0
issues: 0
pending: 12
skipped: 0
blocked: 0

## Gaps

[none yet]
