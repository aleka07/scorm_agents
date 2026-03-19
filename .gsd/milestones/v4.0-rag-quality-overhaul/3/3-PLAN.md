---
phase: 3
plan: 3
wave: 2
---

# Plan 3.3: Tests + Full Regression

## Objective
Write tests validating the Map-Reduce summarizer: chunk grouping, map phase, reduce phase, pipeline integration. Then run the full regression suite to ensure no breakage.

## Context
- `.gsd/phases/3/1-PLAN.md` — Summarizer implementation
- `.gsd/phases/3/2-PLAN.md` — Pipeline changes
- `tests/test_phase12_smart_summarization.py` — Existing summarizer tests (19 tests, will need updates)

## Tasks

<task type="auto">
  <name>Create test_phase3_hierarchical_summarization.py</name>
  <files>tests/test_phase3_hierarchical_summarization.py</files>
  <action>
    Create new test file with these test classes/cases:

    **TestChunkGrouping** (unit, synchronous):
    1. `test_groups_by_heading_0` — chunks with different headings[0] → correct groups
    2. `test_no_heading_sentinel` — chunks with empty headings → grouped under "__no_heading__"
    3. `test_skip_bibliography` — chunks with heading "Библиография" or "References" → skipped
    4. `test_skip_is_case_insensitive` — "REFERENCES" also skipped

    **TestMapPhase** (async):
    5. `test_map_produces_heading_summaries` — mock LLM returns JSON → list[HeadingSummary]
    6. `test_map_respects_concurrency` — verify semaphore bounds (mock LLM with sleep, measure overlap)
    7. `test_map_handles_parse_failure` — mock LLM returns invalid JSON → partial results, no crash

    **TestReducePhase** (async):
    8. `test_reduce_produces_educational_profile` — mock LLM → dict with expected keys

    **TestSummarizeDocumentMapReduce** (async):
    9. `test_full_map_reduce_flow` — provide chunks → mock LLM → EducationalProfile with method="map_reduce"
    10. `test_heading_summaries_saved_to_disk` — check {doc_id}_heading_summaries.json exists
    11. `test_profile_json_has_heading_summaries` — profile JSON includes heading_summaries array
    12. `test_backward_compatible_profile` — profile JSON still has educational_summary, native_toc, chapters

    **TestPipelineIntegration** (async):
    13. `test_pipeline_passes_chunks_to_summarizer` — mock summarize_document, verify chunks arg passed

    Use `unittest.mock.AsyncMock` for LLM, `tmp_path` for file I/O, `DocumentChunk` for test data.
  </action>
  <verify>uv run pytest tests/test_phase3_hierarchical_summarization.py -v</verify>
  <done>13 new tests pass covering grouping, map, reduce, full flow, persistence, and pipeline integration</done>
</task>

<task type="auto">
  <name>Update existing tests + full regression</name>
  <files>tests/test_phase12_smart_summarization.py</files>
  <action>
    1. Update `TestEducationalProfileSummarizer` tests to pass `chunks=[]` parameter to `summarize_document()` (new required parameter). Since chunks is empty, summarizer should still produce a profile (reduce with empty heading summaries → fallback to minimal profile).

    2. Update `TestPipelineNewSummarization.test_pipeline_uses_educational_profile` mock to match new `summarize_document` signature (chunks arg added).

    3. Run full regression: `uv run pytest tests/ -v`
  </action>
  <verify>uv run pytest tests/ -v --tb=short</verify>
  <done>All existing tests pass with updated signatures, full regression suite green</done>
</task>

## Success Criteria
- [ ] 13 new tests in `test_phase3_hierarchical_summarization.py` pass
- [ ] Existing 19 tests in `test_phase12_smart_summarization.py` updated and pass
- [ ] Full regression suite passes: `uv run pytest tests/ -v`
