---
phase: 12
plan: 3
wave: 2
---

# Plan 12.3: Phase 12 Tests + Full Regression

## Objective
Write comprehensive tests for all Phase 12 changes and run full regression to ensure zero new failures.

## Context
- .gsd/SPEC.md
- src/scorm_agents/ingestion/docling_client.py
- src/scorm_agents/ingestion/chapter_extractor.py
- src/scorm_agents/ingestion/summarizer.py
- src/scorm_agents/ingestion/pipeline.py
- src/scorm_agents/architect/tools.py
- tests/test_phase16_docling_serve.py (pattern reference)

## Tasks

<task type="auto">
  <name>Write Phase 12 test suite</name>
  <files>tests/test_phase12_smart_summarization.py (NEW)</files>
  <action>
    Create `tests/test_phase12_smart_summarization.py` with these test classes:

    **1. TestChapterExtractor** (~6 tests):
    - `test_extract_native_toc_from_docling_doc` — mock DoclingDocument JSON with heading nodes, verify TocEntry list
    - `test_extract_native_toc_empty_doc` — document with no headings returns empty list
    - `test_split_markdown_by_h1` — markdown with H1 headings splits correctly
    - `test_split_markdown_by_h2_fallback` — no H1s but has H2s → splits by H2
    - `test_split_markdown_sentence_fallback` — no headings at all → sentence-boundary split
    - `test_export_markdown_from_docling_doc` — verify markdown export from DoclingDocument dict

    **2. TestDoclingServeClientConvertedDoc** (~2 tests):
    - `test_convert_and_chunk_returns_docling_document` — mock response with `document` key, verify ConversionResult has both chunks and docling_document
    - `test_convert_and_chunk_submit_includes_converted_doc` — verify the POST body has `include_converted_doc=true`

    **3. TestEducationalProfileSummarizer** (~3 tests):
    - `test_summarize_document_one_llm_call` — mock LLM, verify exactly 1 ainvoke call, output is EducationalProfile with correct fields
    - `test_summarize_document_saves_chapters_to_disk` — verify chapter .md files written to summaries_dir/doc_id/chapters/
    - `test_summarize_document_json_format` — verify saved JSON has native_toc, educational_summary, chapters map

    **4. TestArchitectToolsNewFormat** (~4 tests):
    - `test_get_document_summary_returns_educational_profile` — mock summary JSON with new format, verify formatted output
    - `test_get_document_toc_returns_native_toc` — mock summary JSON, verify formatted indented list
    - `test_get_chapter_text_reads_chapter_file` — create chapter file on disk, verify tool returns content
    - `test_get_chapter_text_not_found` — request nonexistent chapter, verify helpful error with available chapters

    **5. TestPipelineNewSummarization** (~2 tests):
    - `test_pipeline_uses_educational_profile` — mock remote conversion with converted_doc, verify EducationalProfile in result
    - `test_pipeline_loads_existing_educational_profiles` — write new-format JSON to disk, verify _load_existing_summaries reads it correctly

    All tests use mocks (no real LLM/Docling Serve calls). Follow the pattern from test_phase16_docling_serve.py:
    - Use `pytest.mark.asyncio` for async tests
    - Use `monkeypatch` for mock injection
    - Use `tmp_path` for filesystem fixtures
    - Use `unittest.mock.AsyncMock` for async function mocks
  </action>
  <verify>uv run pytest tests/test_phase12_smart_summarization.py -v --tb=short 2>&1 | tail -30</verify>
  <done>All Phase 12 tests pass (17+ tests). Zero errors, zero warnings.</done>
</task>

<task type="auto">
  <name>Full regression test suite</name>
  <files>tests/</files>
  <action>
    Run the entire test suite to verify no regressions:
    ```bash
    uv run pytest tests/ -v --tb=short 2>&1 | tail -40
    ```
    
    Expected: All tests pass (172+ existing + 17+ new). The 1-2 pre-existing e2e failures (from before Phase 12) are acceptable.
    
    If any NEW failures are found:
    1. Identify the failing test
    2. Check if it's related to the summary format change (old tests reading `summary`/`toc` fields)
    3. Update those tests to use the new `native_toc`/`educational_summary` format
    4. Re-run until zero new failures
  </action>
  <verify>uv run pytest tests/ -v --tb=short 2>&1 | tail -10</verify>
  <done>Full regression passes: 189+ tests passed, 0 new failures (1-2 pre-existing only).</done>
</task>

## Success Criteria
- [ ] tests/test_phase12_smart_summarization.py exists with 17+ tests across 5 classes
- [ ] All Phase 12 tests pass individually
- [ ] Full regression: all tests pass, 0 new failures
- [ ] STATE.md and ROADMAP.md updated with Phase 12 completion
