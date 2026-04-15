---
phase: 6
plan: 1
status: complete
---

# Summary: Plan 6.1 — Chapter Splitting Fix + Architect Instruct-Prefix

## What Was Done

### Task 1: _chapters_from_chunks() in pipeline.py
- Added `_chapters_from_chunks()` that groups chunks by `headings[0]` metadata
- Falls back to `split_markdown_by_chapters()` when no chunks have headings
- Replaced 3 call sites (GPU path with doc, GPU path without doc, local CPU path)

### Task 2: Architect search_documents Instruct-prefix
- Changed `search_documents()` to use `embed_queries()` instead of `aembed_query()`
- Now adds Instruct-prefix for Qwen3-Embedding consistency

### Task 3: Tests
- 4 tests in `test_phase6_chapter_writer.py`:
  - `test_chapters_from_chunks_groups_by_heading` ✅
  - `test_chapters_from_chunks_no_headings_fallback` ✅  
  - `test_chapters_from_chunks_preserves_order` ✅
  - `test_search_documents_uses_embed_queries` ✅

## Files Modified
- `src/scorm_agents/ingestion/pipeline.py` — new function + 3 call site replacements
- `src/scorm_agents/architect/tools.py` — import + embed_queries usage
- `tests/test_phase6_chapter_writer.py` — 4 new tests
