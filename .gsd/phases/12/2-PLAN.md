---
phase: 12
plan: 2
wave: 1
---

# Plan 12.2: Rewrite Summarizer + Architect Tool Updates

## Objective
Replace the old text-based summarizer with the new Hybrid B+C approach (ADR-028): extract native TOC, split chapters to disk, one LLM call for educational profile. Update architect tools to read the new format (ADR-027) and add `get_chapter_text()` tool (ADR-029).

## Context
- .gsd/SPEC.md
- .gsd/DECISIONS.md (ADR-027, ADR-028, ADR-029)
- src/scorm_agents/ingestion/summarizer.py
- src/scorm_agents/ingestion/pipeline.py
- src/scorm_agents/ingestion/chapter_extractor.py (created in Plan 12.1)
- src/scorm_agents/architect/tools.py
- src/scorm_agents/architect/agent.py

## Tasks

<task type="auto">
  <name>Rewrite summarizer.py for educational profile extraction</name>
  <files>src/scorm_agents/ingestion/summarizer.py</files>
  <action>
    Rewrite `summarizer.py` entirely. The new module:

    1. **New data model** — Replace `DocumentSummary` dataclass with `EducationalProfile`:
       ```python
       @dataclass
       class EducationalProfile:
           doc_id: str
           doc_name: str
           native_toc: list[dict]           # [{"level": 1, "title": "...", "page": null}, ...]
           educational_summary: dict         # {"target_audience", "global_description", "core_topics", "extractable_skills"}
           chapters: dict[str, str]          # {"Chapter Title": "chapters/chapter-title.md", ...}
           method: str                       # "hybrid_bc"
       ```

    2. **New function signature**: `summarize_document()` now takes the DoclingDocument dict and chapter info instead of raw text:
       ```python
       async def summarize_document(
           llm: ChatOpenAI,
           doc_id: str,
           doc_name: str,
           toc_entries: list[TocEntry],
           chapters: list[Chapter],
           summaries_dir: Path,
           callbacks: list | None = None,
       ) -> EducationalProfile:
       ```

    3. **Build the LLM prompt** (one call):
       - System prompt: "You are an educational content analyst..."
       - User prompt includes:
         a. The full native TOC (formatted as indented markdown list)
         b. For each chapter: the first 2-3 paragraphs (~500 chars) as "chapter intro"
       - Ask LLM to output JSON with: `target_audience`, `global_description` (2-3 sentences), `core_topics` (list of strings), `extractable_skills` (list of strings)

    4. **Save chapters to disk**: For each `Chapter` from chapter_extractor:
       - Write `summaries_dir / doc_id / "chapters" / "{slug}.md"` where slug is a URL-safe version of the chapter title
       - Build the `chapters` map: `{chapter_title: relative_path_from_summaries_dir}`

    5. **Parse LLM JSON response**: Extract the structured educational_summary dict from the LLM output (look for ```json block, then raw JSON).

    6. **Keep backward-compatible JSON save format**: The `EducationalProfile` gets saved as `{doc_id}.json` — same location as before, but new schema:
       ```json
       {
         "doc_id": "...",
         "doc_name": "...",
         "native_toc": [...],
         "educational_summary": {...},
         "chapters": {"Chapter 1": "doc-id/chapters/chapter-1.md"},
         "method": "hybrid_bc"
       }
       ```

    - Do NOT keep the old `summary`/`toc` text fields.
    - Remove all old constants (SUMMARY_SYSTEM_PROMPT, SECTION_SUMMARY_PROMPT, REDUCE_PROMPT).
    - Remove _single_shot_summary, _map_reduce_summary, _parse_summary_response, _split_by_size.
  </action>
  <verify>uv run python -c "from scorm_agents.ingestion.summarizer import EducationalProfile, summarize_document; print('OK')"</verify>
  <done>summarizer.py completely rewritten with EducationalProfile dataclass, one-LLM-call educational extraction, chapter-to-disk saving.</done>
</task>

<task type="auto">
  <name>Update ingestion pipeline to use new summarizer</name>
  <files>src/scorm_agents/ingestion/pipeline.py</files>
  <action>
    Update `ingest_documents()` in pipeline.py:

    1. **After remote conversion**: Extract DoclingDocument from ConversionResult, run chapter extraction:
       ```python
       from scorm_agents.ingestion.chapter_extractor import (
           extract_native_toc, split_markdown_by_chapters, export_markdown_from_docling_doc
       )

       # After converting each file:
       markdown = export_markdown_from_docling_doc(result.docling_document)
       toc_entries = extract_native_toc(result.docling_document)
       chapters = split_markdown_by_chapters(markdown)
       doc_extractions[doc_id] = (doc_name, toc_entries, chapters)
       ```

    2. **Replace summarization call**: Instead of `summarize_document(llm, doc_id, doc_name, full_text)`, call:
       ```python
       summarize_document(llm, doc_id, doc_name, toc_entries, chapters, summaries_dir, callbacks=callbacks)
       ```

    3. **Update _load_existing_summaries()**: Load `EducationalProfile` instead of `DocumentSummary`. The JSON schema changes from `{summary, toc}` to `{native_toc, educational_summary, chapters}`.

    4. **Update IngestionResult**: Change `summaries: list[DocumentSummary]` to `summaries: list[EducationalProfile]`.

    5. **Local CPU path**: For the local conversion path, DoclingDocument is available from `result.document`. Use `result.document.export_to_markdown()` for markdown. Extract TOC from the actual DoclingDocument object (iterate `result.document.body.children` for heading items).

    - The `full_text = "\n\n".join(c.text for c in chunks)` pattern is NO LONGER needed for summarization. Remove `doc_texts` dict. Chapter extraction replaces it.
    - Keep full_text ONLY if still needed elsewhere (it is not — remove it).
  </action>
  <verify>uv run python -c "from scorm_agents.ingestion.pipeline import ingest_documents, IngestionResult; print('OK')"</verify>
  <done>Pipeline uses chapter_extractor + new summarizer. IngestionResult uses EducationalProfile. Local and remote paths both extract chapters.</done>
</task>

<task type="auto">
  <name>Update architect tools for new summary format + add get_chapter_text()</name>
  <files>src/scorm_agents/architect/tools.py, src/scorm_agents/architect/agent.py</files>
  <action>
    **In tools.py:**

    1. **Update `get_document_summary()`**: Read `educational_summary` from JSON instead of `summary` text field. Return formatted string:
       ```
       Target Audience: {educational_summary.target_audience}
       Description: {educational_summary.global_description}
       Core Topics: {', '.join(educational_summary.core_topics)}
       Extractable Skills: {', '.join(educational_summary.extractable_skills)}
       ```

    2. **Update `get_document_toc()`**: Read `native_toc` list from JSON instead of `toc` text. Format as indented markdown list:
       ```
       - Chapter 1 Title
         - Section 1.1
         - Section 1.2
       - Chapter 2 Title
       ```

    3. **Add `get_chapter_text(doc_id: str, chapter_title: str) -> str` tool (ADR-029)**:
       - Read the summary JSON for the given doc_id
       - Look up `chapter_title` in the `chapters` dict to find the relative path
       - Read and return the chapter markdown file content
       - If chapter not found, return helpful error listing available chapters
       - Truncate to ~8000 chars if the chapter is too long (add "... [truncated]")

    4. Update the return list to include `get_chapter_text` (5 tools now).

    **In agent.py:**

    5. **Update SYSTEM_PROMPT**: Add `get_chapter_text(doc_id, chapter_title)` to the workflow step 2:
       ```
       2. For EACH document, call `get_document_summary(doc_id)` and
       `get_document_toc(doc_id)` to understand its content and structure.
       3. If you need deeper understanding of a specific chapter, call
       `get_chapter_text(doc_id, chapter_title)` with the chapter title from the TOC.
       4. If you need more detail on specific topics, use `search_documents(query)`.
       ```

    - Renumber subsequent steps (design course structure becomes step 5).
  </action>
  <verify>uv run python -c "from scorm_agents.architect.tools import create_architect_tools; from scorm_agents.config import Settings; t = create_architect_tools(Settings()); print(f'{len(t)} tools: {[x.name for x in t]}')"</verify>
  <done>Architect has 5 tools (list_documents, get_document_summary, get_document_toc, get_chapter_text, search_documents). Tools read new JSON format. System prompt references get_chapter_text.</done>
</task>

## Success Criteria
- [ ] `summarizer.py` exports `EducationalProfile` + `summarize_document()` with new signature
- [ ] One LLM call: TOC + chapter intros → structured educational profile JSON
- [ ] Chapters saved as individual `.md` files under `summaries/{doc_id}/chapters/`
- [ ] `summary.json` has `native_toc`, `educational_summary`, `chapters` map
- [ ] `pipeline.py` orchestrates: convert → extract TOC → split chapters → summarize → store
- [ ] `get_chapter_text()` tool added to architect
- [ ] SYSTEM_PROMPT in `agent.py` updated with get_chapter_text workflow
- [ ] All imports execute without error
