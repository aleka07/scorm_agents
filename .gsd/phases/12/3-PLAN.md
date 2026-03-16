---
phase: 12
plan: 3
wave: 2
---

# Plan 12.3: Tests + Full Regression

## Objective
Write comprehensive tests for all Phase 12 changes and run full regression to ensure zero new failures.

## Context
- src/scorm_agents/ingestion/summarizer.py (after Plan 12.1)
- src/scorm_agents/ingestion/pipeline.py (after Plan 12.1)
- src/scorm_agents/architect/tools.py (after Plan 12.2)
- tests/ (existing test patterns)

## Tasks

<task type="auto">
  <name>Write Phase 12 test suite</name>
  <files>tests/test_phase12_summarizer.py</files>
  <action>
    Create `tests/test_phase12_summarizer.py` with these test groups:

    **1. TOC Extraction Tests**:
    - `test_extract_native_toc_basic` — mock DoclingDocument with SectionHeaderItems, verify hierarchical JSON output
    - `test_extract_native_toc_nested` — H1→H2→H3 nesting produces correct tree
    - `test_extract_native_toc_none_doc` — None docling_document returns empty list
    - `test_extract_native_toc_no_headings` — document with no SectionHeaderItems returns empty list

    **2. Chapter Splitting Tests**:
    - `test_split_by_h1_chapters` — mock document with multiple H1s, verify correct splitting
    - `test_split_by_h1_fallback_to_h2` — document with 0-1 H1 but multiple H2, verify H2 splitting
    - `test_split_by_h1_fallback_to_size` — no headings at all, falls back to _split_by_size

    **3. Summarizer Tests**:
    - `test_single_shot_below_threshold` — small doc uses single-shot path
    - `test_map_reduce_above_threshold` — large doc uses map-reduce path
    - `test_threshold_is_30k` — verify SINGLE_SHOT_THRESHOLD == 30_000
    - `test_educational_json_parsing` — verify _parse_educational_json extracts valid JSON
    - `test_educational_json_fallback` — invalid JSON returns {"raw_text": ...}
    - `test_document_summary_has_new_fields` — DocumentSummary has native_toc and educational_summary

    **4. Architect Tool Tests**:
    - `test_get_summary_with_educational_profile` — new format returns enriched response
    - `test_get_summary_backward_compat` — old format still returns summary text
    - `test_get_toc_with_native_toc` — new format renders hierarchical list
    - `test_get_toc_backward_compat` — old format still returns markdown TOC

    **5. Pipeline Integration Tests**:
    - `test_pipeline_passes_docling_doc_to_summarizer` — mock conversion, verify docling_document passed
    - `test_pipeline_uses_export_to_markdown` — verify full_text from export_to_markdown not chunk join

    All tests use mocks (no live LLM/Docling). Follow existing test patterns from test_phase11_syllabus_config.py.
  </action>
  <verify>uv run pytest tests/test_phase12_summarizer.py -v</verify>
  <done>All Phase 12 tests pass. Test file covers TOC extraction, chapter splitting, summarizer paths, architect tools, and pipeline integration.</done>
</task>

<task type="auto">
  <name>Run full regression suite</name>
  <files>tests/</files>
  <action>
    Run the complete test suite to verify zero new regressions:
    ```bash
    uv run pytest tests/ -v --tb=short 2>&1 | tail -30
    ```
    Expected: all tests pass except the 1-2 known pre-existing e2e failures.
    If any new failures appear, fix them before marking complete.
  </action>
  <verify>uv run pytest tests/ -v --tb=short</verify>
  <done>Full regression passes with zero new failures. Only known pre-existing e2e failures remain.</done>
</task>

## Success Criteria
- [ ] All Phase 12 tests pass (expected: ~18-20 tests)
- [ ] Full regression: all existing tests pass
- [ ] Zero new failures introduced
