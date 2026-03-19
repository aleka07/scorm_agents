---
phase: 3
plan: 2
wave: 1
---

# Plan 3.2: Pipeline Integration + Config

## Objective
Wire the new Map-Reduce summarizer into the ingestion pipeline by passing per-doc chunks to `summarize_document()`, and add `summarize_concurrency` to Settings.

## Context
- `.gsd/phases/3/1-PLAN.md` — Summarizer changes (new signature)
- `src/scorm_agents/ingestion/pipeline.py` — Call site at lines 227-234
- `src/scorm_agents/config.py` — Settings class

## Tasks

<task type="auto">
  <name>Add summarize_concurrency to Settings</name>
  <files>src/scorm_agents/config.py</files>
  <action>
    Add after the chunking settings block:

    ```python
    # Summarization (Map-Reduce)
    summarize_concurrency: int = 10  # parallel heading-group LLM calls
    ```

    This is overridable via `SCORM_SUMMARIZE_CONCURRENCY` env var.
  </action>
  <verify>python -c "from scorm_agents.config import Settings; s = Settings(); assert s.summarize_concurrency == 10; print('OK')"</verify>
  <done>summarize_concurrency field exists in Settings with env-override support</done>
</task>

<task type="auto">
  <name>Pass per-doc chunks to summarize_document()</name>
  <files>src/scorm_agents/ingestion/pipeline.py</files>
  <action>
    1. Track per-doc chunks alongside doc_extractions:
       - Change `doc_extractions` type to include chunks: `dict[str, tuple[str, list[TocEntry], list[Chapter], list[DocumentChunk]]]`
       - In the remote path (line 163): change to `doc_extractions[doc_id] = (doc_name, toc_entries, chapters, result.chunks)`
       - In the local path (line 197): change to `doc_extractions[doc_id] = (doc_name, toc_entries, chapters, chunks)`

    2. Update the summarization call (lines 227-234):
       ```python
       summary_tasks = [
           summarize_document(
               llm, doc_id, doc_name, toc_entries, chapters,
               chunks, summaries_dir,
               concurrency=settings.summarize_concurrency,
               callbacks=callbacks,
           )
           for doc_id, (doc_name, toc_entries, chapters, chunks) in doc_extractions.items()
       ]
       ```

    3. Update `_load_existing_summaries()` to include `heading_summaries`:
       ```python
       heading_summaries=data.get("heading_summaries", []),
       ```
       in the EducationalProfile constructor.

    4. Update the comment at line 117-118 to reflect new structure.
  </action>
  <verify>python -c "from scorm_agents.ingestion.pipeline import ingest_documents; print('OK')"</verify>
  <done>Pipeline passes per-doc chunks and concurrency to summarize_document(), loads heading_summaries from disk</done>
</task>

## Success Criteria
- [ ] `Settings.summarize_concurrency` defaults to 10, overridable via `SCORM_SUMMARIZE_CONCURRENCY`
- [ ] Pipeline tracks per-doc chunks and passes them to `summarize_document()`
- [ ] `_load_existing_summaries()` handles new `heading_summaries` field gracefully
- [ ] Both remote and local conversion paths pass chunks correctly
