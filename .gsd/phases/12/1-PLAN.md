---
phase: 12
plan: 1
wave: 1
---

# Plan 12.1: DoclingServeClient → Full DoclingDocument + TOC Extraction + Chapter Splitting

## Objective
Extend the Docling Serve client to return the full DoclingDocument (ADR-025) and build the chapter extraction layer: native TOC parsing from heading nodes and chapter-splitting of full markdown by H1 headings (ADR-026, ADR-028).

## Context
- .gsd/SPEC.md
- .gsd/DECISIONS.md (ADR-025, ADR-026, ADR-028)
- src/scorm_agents/ingestion/docling_client.py
- src/scorm_agents/ingestion/pipeline.py
- src/scorm_agents/config.py

## Tasks

<task type="auto">
  <name>Enable include_converted_doc in DoclingServeClient</name>
  <files>src/scorm_agents/ingestion/docling_client.py</files>
  <action>
    1. In `_submit_task()`, change `"include_converted_doc": "false"` to `"include_converted_doc": "true"`.
    2. In `_fetch_result()`, parse the returned `converted_document` field from the result JSON.
       The Docling Serve response with `include_converted_doc=true` includes a `document` (or `converted_document`) key containing the full DoclingDocument JSON.
    3. Change `convert_and_chunk()` return type to include both chunks AND the raw DoclingDocument dict.
       New signature: `async def convert_and_chunk(...) -> ConversionResult` where `ConversionResult` is a new dataclass:
       ```python
       @dataclass
       class ConversionResult:
           chunks: list[DocumentChunk]
           docling_document: dict | None  # raw DoclingDocument JSON
       ```
    4. Update `_fetch_result()` to return `ConversionResult` instead of bare chunk list.
    - Do NOT break existing callers — pipeline.py already calls `convert_and_chunk()` and accesses the chunks. Update `pipeline.py` to unpack correctly.
  </action>
  <verify>uv run python -c "from scorm_agents.ingestion.docling_client import DoclingServeClient, ConversionResult; print('OK')"</verify>
  <done>DoclingServeClient.convert_and_chunk() returns ConversionResult with both chunks and docling_document. Pipeline.py unpacks correctly.</done>
</task>

<task type="auto">
  <name>Create chapter extraction module</name>
  <files>src/scorm_agents/ingestion/chapter_extractor.py (NEW)</files>
  <action>
    Create a new module `chapter_extractor.py` in `ingestion/` with these functions:

    1. `extract_native_toc(docling_doc: dict) -> list[TocEntry]`
       - Parse the DoclingDocument JSON structure to extract heading nodes.
       - DoclingDocument has a `body` with `children` items. Items with `type: "heading"` or `label: "section_header"` contain the heading text and level.
       - Return a list of `TocEntry(level: int, title: str, page: int | None)` dataclasses.
       - Sort by document order (they're already in order).

    2. `split_markdown_by_chapters(markdown: str) -> list[Chapter]`
       - Split the full markdown export by H1 headings (`# Heading`).
       - Each `Chapter(title: str, content: str)` contains the heading and the text up to the next H1.
       - Fallback chain (ADR-026):
         a. If no H1 found, try H2 (`## Heading`).
         b. If no H2 found, do sentence-boundary-aware splitting: split at sentence boundaries (`. ` or `.\n`) into chunks of ~30k chars each.
       - Return list of Chapter objects.

    3. `export_markdown_from_docling_doc(docling_doc: dict) -> str`
       - Extract full-text markdown from the DoclingDocument JSON.
       - DoclingDocument has an `export_to_markdown()` method when loaded as a proper object, but since we have the raw JSON dict, we need to either:
         a. Reconstruct a DoclingDocument from the JSON and call `export_to_markdown()`, OR
         b. Join the text content of all body items.
       - Prefer option (a) if the `docling_core` package is available (it is — it's a dependency of docling). Use `DoclingDocument.model_validate(docling_doc)` then `.export_to_markdown()`.
       - If reconstruction fails, fall back to joining all chunk texts.

    Data classes:
    ```python
    @dataclass
    class TocEntry:
        level: int       # 1 = H1, 2 = H2, etc.
        title: str
        page: int | None = None

    @dataclass
    class Chapter:
        title: str
        content: str     # full markdown text of this chapter
    ```
  </action>
  <verify>uv run python -c "from scorm_agents.ingestion.chapter_extractor import extract_native_toc, split_markdown_by_chapters, Chapter, TocEntry; print('OK')"</verify>
  <done>chapter_extractor.py exists with extract_native_toc(), split_markdown_by_chapters(), export_markdown_from_docling_doc(), and data classes.</done>
</task>

## Success Criteria
- [ ] `DoclingServeClient.convert_and_chunk()` returns `ConversionResult` with `chunks` + `docling_document`
- [ ] `include_converted_doc` is `"true"` in the Docling Serve request
- [ ] `pipeline.py` correctly unpacks the new return type
- [ ] `chapter_extractor.py` has `extract_native_toc()`, `split_markdown_by_chapters()`, `export_markdown_from_docling_doc()`
- [ ] Fallback chain for chapter splitting: H1 → H2 → sentence-aware split
- [ ] All imports execute without error
