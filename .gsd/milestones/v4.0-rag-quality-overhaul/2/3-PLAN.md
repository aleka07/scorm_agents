---
phase: 2
plan: 3
wave: 2
---

# Plan 2.3: Phase 2 Test Suite + Full Regression

## Objective
Write tests that verify all Phase 2 changes, then run the full test suite (Phase 1 + Phase 2) to ensure no regressions.

## Context
- .gsd/SPEC.md
- .gsd/phases/2/RESEARCH.md
- tests/test_phase1_critical_rag_fixes.py (pattern reference)
- src/scorm_agents/config.py
- src/scorm_agents/writer/agent.py

## Tasks

<task type="auto">
  <name>Create test_phase2_retrieval_quality.py</name>
  <files>tests/test_phase2_retrieval_quality.py</files>
  <action>
    Create `tests/test_phase2_retrieval_quality.py` following the Phase 1 test patterns (unittest.mock, pytest.mark.asyncio). Tests:

    **TestConfigDefaults** (5 tests):
    1. `test_temperature_default` — `get_settings().llm_temperature == 0.3`
    2. `test_reranker_top_n_default` — `get_settings().reranker_top_n == 10`
    3. `test_retrieval_top_n_default` — `get_settings().retrieval_top_n == 10`
    4. `test_similarity_threshold_default` — `get_settings().retrieval_similarity_threshold == 0.45`
    5. `test_retrieval_n_results_default` — `get_settings().retrieval_n_results == 15`

    **TestSimilarityThreshold** (2 tests):
    1. `test_cosine_path_filters_by_threshold` — Mock `VectorStore.query` to return chunks with distances [0.2, 0.3, 0.5, 0.6]. With threshold 0.45, only 2 chunks should survive. Mock `create_embeddings` and verify the returned list length is ≤ 2.
    2. `test_cosine_path_no_chunks_above_threshold` — All chunks below threshold → all survive (no filtering effect).

    **TestNResultsConfig** (1 test):
    1. `test_n_results_passed_to_store_query` — Mock `VectorStore.query` + `create_embeddings`, call `_retrieve_and_rerank` with `settings.retrieval_n_results=15`. Verify `store.query` was called with `n_results=15`, not `50`.

    **TestWriterCitationPrompt** (1 test):
    1. `test_system_prompt_contains_citation_instruction` — Mock LLM, call `write_lesson`, capture the system prompt from `llm.ainvoke` and assert it contains `[Source N]` or `cite`.

    **TestFullSourceChunks** (1 test):
    1. `test_source_chunks_not_truncated` — Mock everything in `write_lesson`, provide source chunks longer than 500 chars. Assert returned `LessonContent.source_chunks` contain the full text (length > 500).

    Total: 10 tests.
  </action>
  <verify>cd /home/gx10-5/projects/scorm_agents && uv run pytest tests/test_phase2_retrieval_quality.py -v 2>&1 | tail -20</verify>
  <done>All 10 tests pass</done>
</task>

<task type="auto">
  <name>Run full regression (Phase 1 + Phase 2)</name>
  <files>(no new files)</files>
  <action>
    Run the Phase 1 test suite to ensure no regressions:
    ```bash
    cd /home/gx10-5/projects/scorm_agents && uv run pytest tests/test_phase1_critical_rag_fixes.py tests/test_phase2_retrieval_quality.py -v
    ```

    If any Phase 1 tests fail, investigate and fix. Likely cause: changed config defaults (e.g., `chunk_max_tokens` — but this was already set to 512, so no regression expected).
  </action>
  <verify>cd /home/gx10-5/projects/scorm_agents && uv run pytest tests/test_phase1_critical_rag_fixes.py tests/test_phase2_retrieval_quality.py -v 2>&1 | tail -5</verify>
  <done>All Phase 1 (7) + Phase 2 (10) = 17 tests pass</done>
</task>

## Success Criteria
- [ ] `tests/test_phase2_retrieval_quality.py` exists with 10 tests
- [ ] All 10 Phase 2 tests pass
- [ ] All 7 Phase 1 tests still pass (no regressions)
