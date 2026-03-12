---
phase: 7
plan: 3
wave: 2
---

# Plan 7.3: Tests + Verification

## Objective
Add targeted tests for the Phase 7 changes and verify the entire test suite passes.

## Context
- .gsd/phases/7/1-PLAN.md
- .gsd/phases/7/2-PLAN.md
- tests/test_integration_upload.py (existing pattern)
- src/scorm_agents/bot/utils.py (new)
- src/scorm_agents/ingestion/pipeline.py (modified)

## Tasks

<task type="auto">
  <name>Write tests for safe_callback_answer and asyncio.to_thread integration</name>
  <files>tests/test_phase7_fixes.py [NEW]</files>
  <action>
    1. Create `tests/test_phase7_fixes.py` with:
       
       a) **test_safe_callback_answer_normal**: Call `safe_callback_answer()` with a mock callback that succeeds — verify `callback.answer()` was called.
       
       b) **test_safe_callback_answer_stale_query**: Call `safe_callback_answer()` with a mock callback that raises `TelegramBadRequest(method="answerCallbackQuery", message="query is too old and response timeout expired")` — verify no exception propagates.
       
       c) **test_safe_callback_answer_other_error**: Call with a mock that raises a different `TelegramBadRequest` — verify it re-raises.
       
       d) **test_convert_and_chunk_sync_exists**: Import `_convert_and_chunk_sync` from `scorm_agents.ingestion.pipeline` and verify it's callable (basic smoke test).
       
       e) **test_ingest_documents_uses_to_thread**: Patch `asyncio.to_thread` in the pipeline module, verify `ingest_documents()` calls it for each document (instead of direct `convert_document` calls).
       
       f) **test_docling_log_suppression**: Import `main` from `scorm_agents.bot.main`, check that the code contains log suppression (grep-style — `ast` or source inspection).
    
    2. Use `pytest.mark.asyncio` for async tests.
    3. Use `unittest.mock` patterns consistent with existing tests.
  </action>
  <verify>uv run pytest tests/test_phase7_fixes.py -v --no-header 2>&1</verify>
  <done>All 6 tests pass. Tests cover: safe callback normal/stale/error paths, _convert_and_chunk_sync existence, to_thread usage verification, log suppression presence.</done>
</task>

<task type="auto">
  <name>Run full test suite and verify no regressions</name>
  <files>tests/</files>
  <action>
    1. Run `uv run pytest tests/ -v --no-header 2>&1 | tail -20`
    2. Verify all tests pass (no failures, no errors).
    3. If any tests fail due to the changes, fix them.
  </action>
  <verify>uv run pytest tests/ -v --no-header 2>&1 | tail -20</verify>
  <done>Full test suite passes with 0 failures, 0 errors. No regressions from Phase 7 changes.</done>
</task>

## Success Criteria
- [ ] `tests/test_phase7_fixes.py` exists with 6 targeted tests
- [ ] All Phase 7 tests pass
- [ ] Full test suite passes with no regressions
