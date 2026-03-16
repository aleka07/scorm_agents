---
phase: 12
plan: 2
status: complete
---

# Summary: Plan 12.2 — Summarizer Rewrite + Architect Tool Updates

## What Was Done

### Task 1: Rewrite summarizer.py
- Replaced `DocumentSummary` with `EducationalProfile` dataclass
- One LLM call: native TOC + chapter intros → structured JSON (target_audience, global_description, core_topics, extractable_skills)
- Chapters saved as individual `.md` files under `summaries/{doc_id}/chapters/`
- Removed all old code: `_single_shot_summary`, `_map_reduce_summary`, `_parse_summary_response`, `_split_by_size`

### Task 2: Update ingestion pipeline
- Remote path: `ConversionResult.docling_document` → `export_markdown_from_docling_doc()` → `extract_native_toc()` → `split_markdown_by_chapters()`
- Local path: `result.document.export_to_markdown()` → same chapter extraction chain
- `_load_existing_summaries()` reads `EducationalProfile` format
- `IngestionResult.summaries` changed from `list[DocumentSummary]` to `list[EducationalProfile]`

### Task 3: Update architect tools
- `get_document_summary()` — reads `educational_summary` dict, formats as profile text
- `get_document_toc()` — reads `native_toc` list, formats as indented markdown
- `get_chapter_text(doc_id, chapter_title)` — NEW tool, reads chapter `.md` from disk
- 5 tools total (was 4)
- System prompt updated with `get_chapter_text` in workflow

## Files Changed
- `src/scorm_agents/ingestion/summarizer.py` — complete rewrite
- `src/scorm_agents/ingestion/pipeline.py` — chapter extraction + new summarizer
- `src/scorm_agents/ingestion/__init__.py` — EducationalProfile export
- `src/scorm_agents/architect/tools.py` — new format + get_chapter_text
- `src/scorm_agents/architect/agent.py` — SYSTEM_PROMPT update
