---
phase: 8
plan: 2
wave: 1
---

# Plan 8.2: LLM max_tokens Config + Phase 8 Tests

## Objective
Increase `llm_max_tokens` default from 8192 to 16384 for longer lesson generation, and add unit tests for all Phase 8 changes (heading classifier, formula enrichment, config).

## Context
- .gsd/phases/8/RESEARCH.md
- src/scorm_agents/config.py
- src/scorm_agents/ingestion/pipeline.py (after Plan 8.1)
- src/scorm_agents/ingestion/docling_client.py (after Plan 8.1)
- tests/test_phase5_retrieval_fixes.py (pattern reference)
- tests/test_phase16_docling_serve.py (pattern reference)

## Tasks

<task type="auto">
  <name>8.2a — Increase llm_max_tokens to 16384</name>
  <files>src/scorm_agents/config.py</files>
  <action>
    Change line 30 in config.py:
    ```python
    # Before:
    llm_max_tokens: int = 8192
    # After:
    llm_max_tokens: int = 16384
    ```

    This is a one-line change. The value is used in `create_llm()` (clients/llm.py L38) as `max_tokens=settings.llm_max_tokens`.

    Avoid:
    - Do NOT change llm_enable_thinking — stays False per ADR-010
    - Do NOT add any new config fields
  </action>
  <verify>uv run python -c "from scorm_agents.config import Settings; s = Settings(); assert s.llm_max_tokens == 16384, f'Expected 16384 got {s.llm_max_tokens}'; print('OK')"</verify>
  <done>Settings().llm_max_tokens == 16384</done>
</task>

<task type="auto">
  <name>8.2b — Unit tests for Phase 8</name>
  <files>tests/test_phase8_chunk_quality.py</files>
  <action>
    Create a new test file `tests/test_phase8_chunk_quality.py` with these test classes:

    **1. TestHeadingClassifier** (3 tests):

    a) `test_classify_headings_returns_skip_set` — Mock `llm.with_structured_output()` to return a `HeadingClassification(skip_headings=["References", "Bibliography"])`. Verify `_classify_headings` returns a set containing those headings merged with the hardcoded `SKIP_HEADINGS`.

    b) `test_classify_headings_fallback_on_error` — Mock `with_structured_output` to raise an exception. Verify `_classify_headings` returns the hardcoded `SKIP_HEADINGS` set only (graceful fallback, no crash).

    c) `test_classify_headings_filters_chunks_in_pipeline` — Create mock chunks with headings including "Chapter 1", "Chapter 2", "References". Mock `_classify_headings` to return `{"References"}`. Verify that after filtering, chunks with heading "References" are removed and chunks with "Chapter 1" and "Chapter 2" remain.

    **2. TestFormulaEnrichment** (1 test):

    a) `test_submit_task_includes_formula_enrichment` — Verify that `DoclingServeClient._submit_task` sends `convert_do_formula_enrichment: "true"` in the form data. Use the same mock pattern as `test_convert_and_chunk_submit_includes_converted_doc` in `test_phase16_docling_serve.py` (capture the POST data and assert the field exists).

    **3. TestMaxTokensConfig** (1 test):

    a) `test_llm_max_tokens_default_16384` — `Settings().llm_max_tokens == 16384`.

    Follow the existing test file patterns:
    - Module docstring with test count
    - Sectioned with `# ────────────────` comments
    - `unittest.TestCase` classes
    - `@pytest.mark.asyncio` for async tests
    - `from unittest.mock import AsyncMock, MagicMock, patch`

    Avoid:
    - Do NOT import or depend on actual LLM/embedding services
    - Do NOT create integration tests that need running services
    - ALL tests must be unit tests with mocks
  </action>
  <verify>uv run pytest tests/test_phase8_chunk_quality.py -v</verify>
  <done>5 tests pass: 3 heading classifier + 1 formula enrichment + 1 config</done>
</task>

## Success Criteria
- [ ] `llm_max_tokens` default is 16384
- [ ] 5 new tests in `test_phase8_chunk_quality.py` all pass
- [ ] All 280+ existing tests still pass (`uv run pytest tests/ -q`)
