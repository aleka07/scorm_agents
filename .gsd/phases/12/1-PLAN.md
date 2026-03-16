---
phase: 12
plan: 1
wave: 1
---

# Plan 12.1: Core Summarizer Rewrite + TOC Extraction

## Objective
Rewrite `summarizer.py` to produce structured educational profiles instead of plain text summaries. Add native TOC extraction from DoclingDocument headings. Update the ingestion pipeline to pass the DoclingDocument to the summarizer and use `export_to_markdown()` for full text. Update the remote Docling client to optionally return converted document data for TOC extraction.

## Context
- .gsd/SPEC.md
- .gsd/ROADMAP.md (Phase 12 description)
- src/scorm_agents/ingestion/summarizer.py
- src/scorm_agents/ingestion/pipeline.py
- src/scorm_agents/ingestion/converter.py
- src/scorm_agents/ingestion/docling_client.py
- src/scorm_agents/ingestion/chunker.py
- src/scorm_agents/config.py

## Tasks

<task type="auto">
  <name>Rewrite summarizer.py with educational Map-Reduce and native TOC</name>
  <files>src/scorm_agents/ingestion/summarizer.py</files>
  <action>
    Complete rewrite of `summarizer.py`:

    1. **Lower SINGLE_SHOT_THRESHOLD** from 100_000 to 30_000 tokens (~100 pages).
       - Avoids "Lost in the Middle" effect for the LLM
       - Reduces vLLM prefill load

    2. **Add `extract_native_toc(docling_document)` function**:
       - Iterate `docling_document.iterate_items()` to find all `SectionHeaderItem` elements
       - Build a hierarchical JSON list: `[{"level": 1, "title": "Chapter 1", "children": [{"level": 2, "title": "Section 1.1", ...}]}]`
       - Import `SectionHeaderItem` from `docling_core.types.doc`
       - This replaces the LLM-hallucinated TOC entirely
       - If docling_document is None (remote path without doc data), return empty list

    3. **Add `split_by_h1_chapters(docling_document)` function**:
       - Iterate `docling_document.iterate_items()`
       - Split document text into chapters at H1 boundaries (level=1 `SectionHeaderItem`)
       - Each chapter = all text items between two H1 headings
       - Use `element.text` for each item, concatenate with newlines
       - Fallback: if only 1 or 0 H1s found, try H2 boundaries
       - Fallback: if still 1 chapter or no DoclingDocument, use `_split_by_size()` (current approach)
       - Return `list[str]` of chapter texts

    4. **New system prompts — "Curriculum Data Extractor" paradigm**:
       - MAP_PROMPT: "You are an educational curriculum data extractor. Extract from this chapter: (1) key concepts/terms with definitions, (2) skills/competencies taught, (3) important facts and rules. Output as JSON: {"concepts": [...], "skills": [...], "facts": [...]}"
       - REDUCE_PROMPT: "You are merging educational extractions from {n} chapters of '{doc_name}'. Synthesize into a global educational profile. Output as JSON: {"target_audience": "...", "global_description": "...", "core_topics": [...], "extractable_skills": [...], "key_definitions": [...]}"
       - SINGLE_SHOT_PROMPT: Same educational extraction but for entire document in one call

    5. **Update `DocumentSummary` dataclass**:
       - Keep existing fields for backward compat: `doc_id`, `doc_name`, `summary`, `toc`, `method`
       - Add new field: `native_toc: list[dict]` (default empty list) — hierarchical heading tree
       - Add new field: `educational_summary: dict | None` (default None) — structured educational profile
       - The `summary` field now stores the `global_description` for backward compat
       - The `toc` field stores markdown-formatted native TOC for backward compat

    6. **Update `summarize_document()` signature**:
       - Add `docling_document` parameter (optional, default None)
       - Extract native TOC from docling_document if available
       - Pass chapter texts from `split_by_h1_chapters()` to map-reduce when above threshold
       - Return `DocumentSummary` with both old and new fields populated

    7. **JSON parsing for LLM educational responses**:
       - Add `_parse_educational_json(content: str) -> dict` helper
       - Extract JSON from ```json code blocks or raw JSON
       - Fallback: if JSON parse fails, return {"raw_text": content}

    What to avoid and WHY:
    - Do NOT remove backward compat fields (summary, toc) — architect tools still read them
    - Do NOT make docling_document required — remote path may not have it initially
    - Do NOT use too-large chunks for map stage — aim for 5-7k tokens per chapter max
  </action>
  <verify>uv run python -c "from scorm_agents.ingestion.summarizer import summarize_document, extract_native_toc, split_by_h1_chapters, DocumentSummary; print('Imports OK')"</verify>
  <done>summarizer.py has extract_native_toc(), split_by_h1_chapters(), educational prompts, updated DocumentSummary with native_toc and educational_summary fields, and SINGLE_SHOT_THRESHOLD=30_000</done>
</task>

<task type="auto">
  <name>Update ingestion pipeline to pass DoclingDocument and use export_to_markdown</name>
  <files>
    src/scorm_agents/ingestion/pipeline.py
    src/scorm_agents/ingestion/docling_client.py
    src/scorm_agents/ingestion/__init__.py
  </files>
  <action>
    1. **Update `pipeline.py` — local path**:
       - After `_convert_and_chunk_sync()`, extract `result.document` (DoclingDocument)
       - Use `result.document.export_to_markdown()` for `full_text` instead of `"\n\n".join(c.text for c in chunks)`
       - Store docling_document in `doc_texts` dict alongside `(doc_name, full_text)`
       - Change `doc_texts` type: `dict[str, tuple[str, str, Any]]` → `(doc_name, full_text, docling_doc)`
       - Pass `docling_document` to `summarize_document()` call

    2. **Update `pipeline.py` — remote GPU path**:
       - Update `docling_client.py` to request `include_converted_doc=true`
       - Parse the returned DoclingDocument JSON into a usable object
       - However, the remote path returns raw JSON, not a Python DoclingDocument object
       - For the remote path: extract headings from the returned document JSON directly
       - Add a `_extract_headings_from_json(doc_json: dict) -> list[dict]` helper
       - Pass `docling_document=None` but add `native_toc_override` parameter to `summarize_document()`
       - OR simpler: use `export_to_markdown()` equivalent from chunks (join chunk texts)
       - Decision: Keep remote path using chunk-joined text + extract headings from chunk metadata
       - The chunks already have `headings` metadata — aggregate unique headings from all chunks as a flat TOC
       - Add `_build_toc_from_chunks(chunks: list[DocumentChunk]) -> list[dict]` to pipeline.py

    3. **Update `pipeline.py` — summarize call**:
       - Pass `docling_document` (local path) or `None` (remote path) + `native_toc_override` (from chunks)
       - Update `summarize_document` to accept `native_toc_override: list[dict] | None = None`

    4. **Update `__init__.py`**:
       - No changes needed if DocumentSummary import still works (it will)

    What to avoid and WHY:
    - Do NOT try to reconstruct DoclingDocument from remote JSON — too complex and fragile
    - Do NOT break the existing chunk-based flow — chunks still need to be embedded and stored
    - Do NOT change the summary JSON filename pattern — architect tools depend on `{doc_id}.json`
  </action>
  <verify>uv run python -c "from scorm_agents.ingestion.pipeline import ingest_documents; print('Pipeline import OK')"</verify>
  <done>pipeline.py passes DoclingDocument (local) or chunk-derived TOC (remote) to summarizer. full_text uses export_to_markdown() for local path. Summary JSON includes native_toc and educational_summary.</done>
</task>

## Success Criteria
- [ ] `SINGLE_SHOT_THRESHOLD` is 30_000 tokens
- [ ] `extract_native_toc()` extracts hierarchical headings from DoclingDocument
- [ ] `split_by_h1_chapters()` splits text by H1 headings (H2 fallback)
- [ ] Educational Map-Reduce prompts produce structured JSON output
- [ ] `DocumentSummary` has `native_toc` and `educational_summary` fields
- [ ] Pipeline uses `export_to_markdown()` for full_text (local path)
- [ ] Remote path builds TOC from chunk heading metadata
- [ ] Saved summary JSON includes new fields
- [ ] All imports succeed without errors
