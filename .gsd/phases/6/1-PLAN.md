---
phase: 6
plan: 1
wave: 1
---

# Plan 6.1: Revert Summarizer to Single-Shot Hybrid B+C + Update Tests

## Objective
Revert `summarize_document()` from Map-Reduce (122+ LLM calls, ~30 min) to single-shot Hybrid B+C (1 LLM call, ~30s) per ADR-049. Keep Map-Reduce functions as dead code for future re-enablement. Update all tests that assert Map-Reduce behavior.

## Context
- .gsd/SPEC.md
- .gsd/phases/6/RESEARCH.md
- src/scorm_agents/ingestion/summarizer.py
- tests/test_phase3_hierarchical_summarization.py

## Tasks

<task type="auto">
  <name>Rewrite summarize_document() to use Hybrid B+C</name>
  <files>src/scorm_agents/ingestion/summarizer.py</files>
  <action>
    Rewrite the body of `summarize_document()` (L241-338) to:
    1. Format TOC via existing `_format_toc(toc_entries)` (L345)
    2. Extract chapter intros via existing `_extract_chapter_intros(chapters)` (L358)
    3. Build prompt via existing `_build_user_prompt(doc_name, toc_text, chapter_intros)` (L375)
    4. Single `llm.ainvoke([SystemMessage(EDUCATIONAL_PROFILE_SYSTEM_PROMPT), HumanMessage(user_prompt)])` call
    5. Parse response via existing `_parse_json_response(response.content)` (L394)
    6. Set `method="hybrid_bc"` in returned `EducationalProfile`
    7. Set `heading_summaries=[]` (empty list, not omitted — backward-compatible)
    8. Still save chapters via `_save_chapters_to_disk()` — no change
    9. Still save profile JSON to `{doc_id}.json` — no change
    10. Skip saving `{doc_id}_heading_summaries.json` (no heading summaries to save)
    
    Keep signature identical: `chunks` parameter stays but is unused.
    Keep `concurrency` parameter — unused but prevents breaking callers.
    Update module docstring at top of file: change description from Map-Reduce to Hybrid B+C.
    
    Do NOT delete: `_group_chunks_by_heading`, `_summarize_heading_group`, `_map_heading_summaries`,
    `_reduce_to_profile`, `HeadingSummary`, `MAP_SYSTEM_PROMPT`, `REDUCE_SYSTEM_PROMPT`.
    These stay as dead code per ADR-049.
  </action>
  <verify>uv run python -c "import ast; ast.parse(open('src/scorm_agents/ingestion/summarizer.py').read()); print('OK')"</verify>
  <done>summarize_document() body uses 1 LLM call with EDUCATIONAL_PROFILE_SYSTEM_PROMPT. method="hybrid_bc". Old Map-Reduce functions intact as dead code.</done>
</task>

<task type="auto">
  <name>Update tests for Hybrid B+C behavior</name>
  <files>tests/test_phase3_hierarchical_summarization.py</files>
  <action>
    1. **TestSummarizeDocumentMapReduce** — rename to `TestSummarizeDocumentHybridBC`:
       - `_make_map_reduce_llm()` → `_make_hybrid_bc_llm()`: return 1 LLM response (not 2),
         containing `{target_audience, global_description, core_topics, extractable_skills}`
       - `test_full_map_reduce_flow` → `test_full_hybrid_bc_flow`:
         Assert `profile.method == "hybrid_bc"`, assert `llm.ainvoke.call_count == 1`
       - `test_heading_summaries_saved_to_disk`:
         Remove — heading summaries JSON no longer saved
       - `test_profile_json_has_heading_summaries`:
         Change assertion: `heading_summaries` should be `[]` (empty list)
       - `test_backward_compatible_profile`: keep, update `method` assertion to `"hybrid_bc"`
    
    2. **TestPipelineIntegration** — update mock profile:
       - Change `method="map_reduce"` → `method="hybrid_bc"` in `mock_profile`
    
    3. **Add new test** `test_empty_chapters_and_toc`:
       - Pass empty `chapters=[]` and `toc=[]`
       - Assert profile is still produced with valid defaults
       - Assert 1 LLM call made
    
    4. **Keep unchanged**: TestChunkGrouping (4 tests), TestMapPhase (3 tests), TestReducePhase (1 test)
       These test dead-code functions that still exist.
  </action>
  <verify>uv run pytest tests/test_phase3_hierarchical_summarization.py -v --timeout=60</verify>
  <done>All updated tests pass. method="hybrid_bc" asserted. Only 1 LLM call per summarize_document(). TestChunkGrouping/MapPhase/ReducePhase unchanged and passing.</done>
</task>

<task type="auto">
  <name>Run full regression suite</name>
  <files>tests/</files>
  <action>
    Run the entire test suite to confirm no regressions from the summarizer revert.
    Fix any failing tests that reference the old Map-Reduce behavior.
  </action>
  <verify>uv run pytest tests/ -v --timeout=60</verify>
  <done>All tests pass (0 failures, 0 errors).</done>
</task>

## Success Criteria
- [ ] `summarize_document()` uses exactly 1 LLM call (Hybrid B+C, `EDUCATIONAL_PROFILE_SYSTEM_PROMPT`)
- [ ] `EducationalProfile.method` is `"hybrid_bc"`
- [ ] `heading_summaries` saved as `[]` in profile JSON
- [ ] No `_heading_summaries.json` file created
- [ ] Map-Reduce functions remain as dead code (not deleted)
- [ ] All unit tests pass (≥100 tests)
