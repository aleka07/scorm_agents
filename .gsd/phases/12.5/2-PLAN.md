---
phase: 12.5
plan: 2
wave: 1
---

# Plan 12.5.2: Tests + Full Regression

## Objective
Validate Phase 12.5 code changes with targeted unit tests and full regression suite. Tests cover: config defaults, cosine-ranked retrieval path, reranker-enabled path (unchanged behavior), and conditional health check.

## Context
- .gsd/phases/12.5/1-PLAN.md
- src/scorm_agents/config.py
- src/scorm_agents/writer/agent.py
- src/scorm_agents/cli.py
- tests/test_phase12_smart_summarization.py (existing pattern reference)

## Tasks

<task type="auto">
  <name>Create test file for Phase 12.5</name>
  <files>tests/test_phase12_5_reranker_bypass.py</files>
  <action>
    Create `tests/test_phase12_5_reranker_bypass.py` with these test classes:

    **1. TestRerankerBypassConfig** (3 tests)
    - `test_reranker_enabled_defaults_false`: `Settings()` → `reranker_enabled is False`
    - `test_retrieval_top_n_defaults_15`: `Settings()` → `retrieval_top_n == 15`
    - `test_reranker_enabled_env_override`: With `SCORM_RERANKER_ENABLED=true` → `reranker_enabled is True`

    **2. TestCosineRankedRetrieval** (3 tests, async)
    - `test_cosine_path_returns_top_n_by_distance`: Mock `VectorStore.query` to return documents + distances. Settings with `reranker_enabled=False, retrieval_top_n=3`. Assert returned chunks are sorted by distance (best first), limited to 3.
    - `test_cosine_path_deduplicates_keeps_best_distance`: Two queries return overlapping chunks with different distances. Assert final list has deduplicated chunks with the best (smallest) distance kept.
    - `test_cosine_path_empty_results`: Mock query returns empty. Assert returns `[]`.

    **3. TestRerankerEnabledPath** (1 test, async)
    - `test_reranker_path_calls_reranker_client`: Settings with `reranker_enabled=True`. Mock VectorStore and RerankerClient. Assert `RerankerClient.rerank()` is called with the correct args, and returned chunks are in reranked order.

    **4. TestHealthCheckConditional** (2 tests, async)
    - `test_health_check_disabled_shows_skip`: Settings with `reranker_enabled=False`. Mock `httpx.AsyncClient` for LLM + Embedding. Capture typer.echo output. Assert "⏭ Reranker: Disabled" in output.
    - `test_health_check_enabled_pings_reranker`: Settings with `reranker_enabled=True`. Mock all 3 endpoints. Assert "✅ Reranker:" in output.

    **Mock patterns** — follow `test_phase12_smart_summarization.py`:
    - `unittest.mock.patch` for external services
    - `pytest.mark.asyncio` for async tests
    - `unittest.mock.AsyncMock` for async functions
    - Settings created directly: `Settings(reranker_enabled=False, ...)`
  </action>
  <verify>
    ```bash
    uv run pytest tests/test_phase12_5_reranker_bypass.py -v
    ```
    Expected: 9 tests, all pass
  </verify>
  <done>9 tests pass in `test_phase12_5_reranker_bypass.py`.</done>
</task>

<task type="auto">
  <name>Full regression test suite</name>
  <files>tests/</files>
  <action>
    Run the full test suite and verify zero NEW failures:

    ```bash
    uv run pytest tests/ -v --tb=short
    ```

    Expected baseline: ~192 passed, 1 known pre-existing e2e failure.
    Any failure that didn't exist before Phase 12.5 is a blocker.
  </action>
  <verify>
    ```bash
    uv run pytest tests/ -v --tb=short 2>&1 | tail -20
    ```
    Expected: All pass (except 1 known pre-existing e2e failure). Zero new failures.
  </verify>
  <done>Full regression passes with zero new failures. Phase 12.5 test count: baseline + 9 new.</done>
</task>

## Success Criteria
- [ ] 9 Phase 12.5 tests pass (config, cosine retrieval, reranker path, health check)
- [ ] Full regression: zero new failures
- [ ] Test file follows existing patterns from `test_phase12_smart_summarization.py`
