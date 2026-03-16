---
phase: 12
plan: 1
status: complete
---

# Summary: Plan 12.1 — DoclingServeClient + Chapter Extraction

## What Was Done

### Task 1: Enable include_converted_doc in DoclingServeClient
- Changed `include_converted_doc` from `"false"` to `"true"` in `_submit_task()`
- Created `ConversionResult` dataclass with `chunks` and `docling_document` fields
- Updated `_fetch_result()` to return `ConversionResult` — extracts `document`/`converted_document` from result JSON
- Updated `convert_and_chunk()` return type from `list[DocumentChunk]` to `ConversionResult`

### Task 2: Create chapter_extractor.py
- `extract_native_toc(docling_doc)` — parses heading nodes from DoclingDocument JSON (supports both `main_text` and `body.children` formats)
- `split_markdown_by_chapters(markdown)` — H1→H2→sentence-boundary fallback chain (ADR-026)
- `export_markdown_from_docling_doc(docling_doc)` — reconstructs DoclingDocument via `docling_core` or falls back to text joining
- Data classes: `TocEntry(level, title, page)`, `Chapter(title, content)`

## Files Changed
- `src/scorm_agents/ingestion/docling_client.py` — ConversionResult, include_converted_doc
- `src/scorm_agents/ingestion/chapter_extractor.py` — NEW
